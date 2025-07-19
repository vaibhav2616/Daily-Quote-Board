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


