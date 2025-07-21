const state = {
  selectedCategory: "All",
  search: "",
};

const el = {
  healthText: document.getElementById("health-text"),
  randomCategory: document.getElementById("random-category"),
  surpriseBtn: document.getElementById("surprise-btn"),
  spotlightText: document.getElementById("spotlight-text"),
  spotlightMeta: document.getElementById("spotlight-meta"),
  quoteForm: document.getElementById("quote-form"),
  quoteText: document.getElementById("quote-text"),
  quoteAuthor: document.getElementById("quote-author"),
  quoteCategory: document.getElementById("quote-category"),
  formFeedback: document.getElementById("form-feedback"),
  quoteCount: document.getElementById("quote-count"),
  searchInput: document.getElementById("search-input"),
  categoryFilters: document.getElementById("category-filters"),
  quotesList: document.getElementById("quotes-list"),
  apiLog: document.getElementById("api-log"),
  clearLogBtn: document.getElementById("clear-log-btn"),
};

/**
 * Helper around fetch() that logs every request/response into the Live API Inspector.
 */
async function apiRequest(path, options = {}) {
  const method = options.method || "GET";
  const started = performance.now();
  const response = await fetch(path, options);
  const elapsedMs = Math.round(performance.now() - started);
  const data = await response.json();

  appendApiLog(method, path, response.status, elapsedMs, data);

  if (!response.ok) {
    throw new Error(data.error || `Request failed with status ${response.status}`);
  }
  return data;
}

function appendApiLog(method, path, status, elapsedMs, payload) {
  const entry = document.createElement("div");
  entry.className = "log-entry";

  const top = document.createElement("div");
  top.className = "log-top";

  const left = document.createElement("span");
  left.textContent = `${method} ${path}`;

  const right = document.createElement("span");
  right.className = status >= 400 ? "status-err" : "status-ok";
  right.textContent = `${status} (${elapsedMs}ms)`;

  top.append(left, right);

  const preview = document.createElement("pre");
  preview.className = "log-preview";
  const text = JSON.stringify(payload, null, 2);
  preview.textContent = text.length > 260 ? `${text.slice(0, 260)}...` : text;

  entry.append(top, preview);
  el.apiLog.prepend(entry);
}

