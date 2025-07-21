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


