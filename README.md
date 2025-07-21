# Daily Quote Board

**Level 1 — Beginner Foundation**

A zero-dependency Python HTTP API and interactive web app that teaches how the web works from scratch without hiding behind a framework.

![Daily Quote Board Preview](preview.png)

## What You Will Learn

- Serving HTML, CSS, and JavaScript directly from Python using `http.server.ThreadingHTTPServer`
- Handling HTTP methods (`GET`, `POST`, `DELETE`, `OPTIONS`) and status codes (`200`, `201`, `400`, `404`)
- Parsing URL query strings (`?category=...&search=...`) and JSON request bodies
- Thread-safe file persistence using Python's `json` module and `threading.Lock`
- Connecting a beginner-friendly frontend UI to the backend using `fetch()` and watching calls in the built-in **Live API Inspector**

## Project Structure

```text
daily-quote-board/
├── app.py              # Entrypoint to start the server
├── server.py           # HTTP router + QuoteStore JSON storage
├── static/
│   ├── index.html      # Page structure
│   ├── styles.css      # Clean daylight styling
│   └── app.js          # Frontend fetch() logic + Live API Inspector
├── data/
│   └── quotes.json     # Auto-created on first run
└── tests/
    └── test_api.py     # Automated API & static asset tests
```

## How to Run

No third-party installation is required to run the server:

```bash
python app.py
```

Open **http://127.0.0.1:8000** in your browser.

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Server status and total quote count |
| `GET` | `/api/quotes` | List quotes (supports `?category=` and `?search=`) |
| `GET` | `/api/quotes/random` | Return a random quote (supports `?category=`) |
| `POST` | `/api/quotes` | Add a quote (`text`, `author`, `category`) |
| `POST` | `/api/quotes/{id}/like` | Increment a quote's like counter |
| `DELETE` | `/api/quotes/{id}` | Delete a quote by ID |

## Running Tests

```bash
pip install -r requirements.txt
python -m pytest
```

## Next Challenges to Try

1. Add an edit (`PUT /api/quotes/{id}`) endpoint and an Edit button in the UI.
2. Add a `sort=likes` query parameter to sort quotes by popularity.
3. Export quotes to CSV via a new `GET /api/quotes/export` endpoint.
