"""Pure-Python HTTP server and JSON storage for Daily Quote Board.

This module intentionally uses ONLY Python's standard library so learners
can see how HTTP routing, JSON serialization, static file serving, and
file-based persistence work under the hood before adopting a framework.
"""

from __future__ import annotations

import json
import mimetypes
import random
import threading
from datetime import datetime, timezone
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DEFAULT_DATA_FILE = BASE_DIR / "data" / "quotes.json"

SEED_QUOTES: list[dict[str, Any]] = [
    {
        "id": 1,
        "text": "Simple is better than complex. Readability counts.",
        "author": "Tim Peters (The Zen of Python)",
        "category": "Python",
        "likes": 4,
        "created_at": "2026-01-01T09:00:00Z",
    },
    {
        "id": 2,
        "text": "First, solve the problem. Then, write the code.",
        "author": "John Johnson",
        "category": "Mindset",
        "likes": 6,
        "created_at": "2026-01-02T09:00:00Z",
    },
    {
        "id": 3,
        "text": "Every great web app is just HTTP requests, structured data, and thoughtful UI.",
        "author": "Beginner Foundation",
        "category": "Web Dev",
        "likes": 3,
        "created_at": "2026-01-03T09:00:00Z",
    },
    {
        "id": 4,
        "text": "Debugging is like being the detective in a crime movie where you are also the murderer.",
        "author": "Filipe Fortes",
        "category": "Debugging",
        "likes": 8,
        "created_at": "2026-01-04T09:00:00Z",
    },
    {
        "id": 5,
        "text": "Make it work, make it right, make it fast — in that exact order.",
        "author": "Kent Beck",
        "category": "Mindset",
        "likes": 5,
        "created_at": "2026-01-05T09:00:00Z",
    },
    {
        "id": 6,
        "text": "Errors should never pass silently unless explicitly silenced.",
        "author": "Tim Peters (The Zen of Python)",
        "category": "Python",
        "likes": 5,
        "created_at": "2026-01-06T09:00:00Z",
    },
]


class QuoteStore:
    """Thread-safe JSON file store for quotes."""

    def __init__(self, data_file: Path = DEFAULT_DATA_FILE) -> None:
        self.data_file = Path(data_file)
        self._lock = threading.Lock()
        self._ensure_initialized()

    def _ensure_initialized(self) -> None:
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.data_file.exists():
            self._write_all(list(SEED_QUOTES))

    def _read_all(self) -> list[dict[str, Any]]:
        with self.data_file.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, list):
            return []
        return data

    def _write_all(self, quotes: list[dict[str, Any]]) -> None:
        with self.data_file.open("w", encoding="utf-8") as fh:
            json.dump(quotes, fh, indent=2, ensure_ascii=False)

    def count(self) -> int:
        with self._lock:
            return len(self._read_all())

    def categories(self) -> list[str]:
        with self._lock:
            return sorted({q["category"] for q in self._read_all()})

    def list_quotes(
        self, category: str | None = None, search: str | None = None
    ) -> list[dict[str, Any]]:
        with self._lock:
            quotes = self._read_all()

        if category and category.lower() != "all":
            cat_lower = category.strip().lower()
            quotes = [q for q in quotes if q["category"].lower() == cat_lower]

        if search:
            term = search.strip().lower()
            quotes = [
                q
                for q in quotes
                if term in q["text"].lower()
                or term in q["author"].lower()
                or term in q["category"].lower()
            ]

        return list(reversed(quotes))  # Newest first for a lively board

    def get_random_quote(self, category: str | None = None) -> dict[str, Any] | None:
        matches = self.list_quotes(category=category)
        if not matches:
            return None
        return random.choice(matches)

    def add_quote(self, text: str, author: str, category: str) -> dict[str, Any]:
        clean_text = text.strip()
        clean_author = author.strip()
        clean_category = category.strip()

        if not clean_text or len(clean_text) > 300:
            raise ValueError("Quote text must be between 1 and 300 characters.")
        if not clean_author or len(clean_author) > 80:
            raise ValueError("Author must be between 1 and 80 characters.")
        if not clean_category or len(clean_category) > 40:
            raise ValueError("Category must be between 1 and 40 characters.")

        with self._lock:
            quotes = self._read_all()
            next_id = max((q["id"] for q in quotes), default=0) + 1
            new_quote = {
                "id": next_id,
                "text": clean_text,
                "author": clean_author,
                "category": clean_category,
                "likes": 0,
                "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
            quotes.append(new_quote)
            self._write_all(quotes)
            return new_quote

    def like_quote(self, quote_id: int) -> dict[str, Any] | None:
        with self._lock:
            quotes = self._read_all()
            for quote in quotes:
                if quote["id"] == quote_id:
                    quote["likes"] = int(quote.get("likes", 0)) + 1
                    self._write_all(quotes)
                    return quote
        return None

    def delete_quote(self, quote_id: int) -> bool:
        with self._lock:
            quotes = self._read_all()
            remaining = [q for q in quotes if q["id"] != quote_id]
            if len(remaining) == len(quotes):
                return False
            self._write_all(remaining)
            return True


class QuoteRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler serving both REST JSON endpoints and static UI files."""

    store: QuoteStore  # Attached dynamically by create_server()
    static_dir: Path = STATIC_DIR

    def log_message(self, format: str, *args: Any) -> None:
        """Print concise request logs to the terminal for learning visibility."""
        print(f"[{self.log_date_time_string()}] {format % args}")

    # ------------------------------------------------------------------
    # Response Helpers
    # ------------------------------------------------------------------
    def _send_cors_headers(self) -> None:
        # Allowing all origins makes local API testing easy for beginners.
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, file_path: Path) -> None:
        resolved_root = self.static_dir.resolve()
        resolved_target = file_path.resolve()

        # Prevent directory traversal outside static/
        if resolved_root not in resolved_target.parents and resolved_target != resolved_root:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Access denied"})
            return

        if not resolved_target.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static file not found"})
            return

        mime_type, _ = mimetypes.guess_type(str(resolved_target))
        content = resolved_target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self) -> dict[str, Any]:
        length_header = self.headers.get("Content-Length")
        if not length_header:
            raise ValueError("Request body is required.")
        try:
            content_length = int(length_header)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc

        if content_length <= 0 or content_length > 65536:
            raise ValueError("Request body size out of range.")

        raw = self.rfile.read(content_length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Invalid JSON body.") from exc

        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data

    @staticmethod
    def _parse_quote_id(segment: str) -> int | None:
        try:
            value = int(segment)
            return value if value > 0 else None
        except ValueError:
            return None

    # ------------------------------------------------------------------
    # HTTP Method Handlers
    # ------------------------------------------------------------------
    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        query = parse_qs(parsed.query)

        # Static Frontend Routes
        if path in ("/", "/index.html"):
            self._send_file(self.static_dir / "index.html")
            return
        if path.startswith("/static/"):
            rel_path = path[len("/static/") :]
            self._send_file(self.static_dir / rel_path)
            return

        # REST API Routes
        if path == "/api/health":
            self._send_json(
                HTTPStatus.OK,
                {
                    "status": "ok",
                    "service": "daily-quote-board",
                    "total_quotes": self.store.count(),
                },
            )
            return

        if path == "/api/quotes":
            category = query.get("category", [None])[0]
            search = query.get("search", [None])[0]
            quotes = self.store.list_quotes(category=category, search=search)
            self._send_json(
                HTTPStatus.OK,
                {
                    "quotes": quotes,
                    "count": len(quotes),
                    "categories": self.store.categories(),
                },
            )
            return

        if path == "/api/quotes/random":
            category = query.get("category", [None])[0]
            quote = self.store.get_random_quote(category=category)
            if quote is None:
                self._send_json(
                    HTTPStatus.NOT_FOUND,
                    {"error": "No quotes matched that category."},
                )
                return
            self._send_json(HTTPStatus.OK, {"quote": quote})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})

    def do_POST(self) -> None:
        path = urlparse(self.path).path

        if path == "/api/quotes":
            try:
                body = self._read_json_body()
                text = str(body.get("text", ""))
                author = str(body.get("author", ""))
                category = str(body.get("category", ""))
                quote = self.store.add_quote(text=text, author=author, category=category)
            except ValueError as err:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(err)})
                return
            self._send_json(HTTPStatus.CREATED, {"quote": quote})
            return

        parts = [p for p in path.split("/") if p]
        if len(parts) == 4 and parts[0] == "api" and parts[1] == "quotes" and parts[3] == "like":
            quote_id = self._parse_quote_id(parts[2])
            if quote_id is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid quote id."})
                return
            updated = self.store.like_quote(quote_id)
            if updated is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Quote not found."})
                return
            self._send_json(HTTPStatus.OK, {"quote": updated})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})

    def do_DELETE(self) -> None:
        path = urlparse(self.path).path
        parts = [p for p in path.split("/") if p]
        if len(parts) == 3 and parts[0] == "api" and parts[1] == "quotes":
            quote_id = self._parse_quote_id(parts[2])
            if quote_id is None:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid quote id."})
                return
            deleted = self.store.delete_quote(quote_id)
            if not deleted:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "Quote not found."})
                return
            self._send_json(HTTPStatus.OK, {"deleted": True, "id": quote_id})
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})


def create_server(
    host: str = "127.0.0.1",
    port: int = 8000,
    store: QuoteStore | None = None,
) -> ThreadingHTTPServer:
    """Create a configured ThreadingHTTPServer instance."""
    active_store = store or QuoteStore()

    class BoundHandler(QuoteRequestHandler):
        pass

    BoundHandler.store = active_store
    BoundHandler.static_dir = STATIC_DIR
    return ThreadingHTTPServer((host, port), BoundHandler)
