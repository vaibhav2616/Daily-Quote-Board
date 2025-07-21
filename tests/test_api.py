"""Automated API & static UI tests for daily-quote-board."""

import http.client
import json
import threading
from pathlib import Path

import pytest

from server import QuoteStore, create_server


@pytest.fixture()
def live_server(tmp_path: Path):
    """Start an isolated HTTP server backed by a temporary quotes JSON file."""
    data_file = tmp_path / "quotes.json"
    store = QuoteStore(data_file)
    server = create_server(host="127.0.0.1", port=0, store=store)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield ("127.0.0.1", port)
    finally:
        server.shutdown()
        server.server_close()


def request_json(server_addr: tuple[str, int], method: str, path: str, payload: dict | None = None):
    """Send a direct HTTP request (bypassing system proxies) and return (status, body)."""
    host, port = server_addr
    conn = http.client.HTTPConnection(host, port, timeout=5)
    body_bytes = None
    headers = {}
    if payload is not None:
        body_bytes = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    try:
        conn.request(method, path, body=body_bytes, headers=headers)
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8")
        content_type = resp.getheader("Content-Type", "")
        parsed = json.loads(raw) if "application/json" in content_type else raw
        return resp.status, parsed
    finally:
        conn.close()


def test_serves_homepage_and_static_assets(live_server: tuple[str, int]):
    status_html, html = request_json(live_server, "GET", "/")
    assert status_html == 200
    assert "Daily Quote Board" in html

    status_css, css = request_json(live_server, "GET", "/static/styles.css")
    assert status_css == 200
    assert "--bg" in css

    status_js, js = request_json(live_server, "GET", "/static/app.js")
    assert status_js == 200
    assert "fetch(" in js


def test_health_and_initial_seed_quotes(live_server: tuple[str, int]):
    status, health = request_json(live_server, "GET", "/api/health")
    assert status == 200
    assert health["status"] == "ok"
    assert health["total_quotes"] >= 5

    status_q, quotes_resp = request_json(live_server, "GET", "/api/quotes")
    assert status_q == 200
    assert quotes_resp["count"] == health["total_quotes"]
    assert len(quotes_resp["categories"]) >= 3


def test_filter_and_random_quote(live_server: tuple[str, int]):
    status, filtered = request_json(live_server, "GET", "/api/quotes?category=Python")
    assert status == 200
    assert filtered["count"] >= 1
    assert all(q["category"] == "Python" for q in filtered["quotes"])

    status_r, random_resp = request_json(live_server, "GET", "/api/quotes/random?category=Python")
    assert status_r == 200
    assert random_resp["quote"]["category"] == "Python"

    status_miss, err = request_json(live_server, "GET", "/api/quotes/random?category=NonExistent")
    assert status_miss == 404
    assert "error" in err


def test_create_like_and_delete_quote_flow(live_server: tuple[str, int]):
    # Create validation failure
    bad_status, bad_body = request_json(
        live_server, "POST", "/api/quotes", {"text": "", "author": "Ada", "category": "Python"}
    )
    assert bad_status == 400
    assert "error" in bad_body

    # Create valid quote
    create_status, created = request_json(
        live_server,
        "POST",
        "/api/quotes",
        {"text": "Readability counts.", "author": "Tim Peters", "category": "Python"},
    )
    assert create_status == 201
    quote_id = created["quote"]["id"]
    assert created["quote"]["likes"] == 0

    # Like quote
    like_status, liked = request_json(live_server, "POST", f"/api/quotes/{quote_id}/like")
    assert like_status == 200
    assert liked["quote"]["likes"] == 1

    # Search finds newly created quote
    search_status, search_resp = request_json(live_server, "GET", "/api/quotes?search=Readability")
    assert search_status == 200
    assert any(q["id"] == quote_id for q in search_resp["quotes"])

    # Delete quote
    del_status, del_resp = request_json(live_server, "DELETE", f"/api/quotes/{quote_id}")
    assert del_status == 200
    assert del_resp["deleted"] is True

    # Deleting again returns 404
    del_again_status, _ = request_json(live_server, "DELETE", f"/api/quotes/{quote_id}")
    assert del_again_status == 404
