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

async function checkHealth() {
  try {
    const data = await apiRequest("/api/health");
    el.healthText.textContent = `Online • ${data.total_quotes} quotes`;
  } catch {
    el.healthText.textContent = "Server offline";
  }
}

async function loadRandomQuote() {
  const cat = el.randomCategory.value;
  const query = cat && cat !== "All" ? `?category=${encodeURIComponent(cat)}` : "";
  try {
    const data = await apiRequest(`/api/quotes/random${query}`);
    const q = data.quote;
    el.spotlightText.textContent = `"${q.text}"`;
    el.spotlightMeta.textContent = `— ${q.author} • ${q.category} • ♥ ${q.likes}`;
  } catch (err) {
    el.spotlightText.textContent = err.message;
    el.spotlightMeta.textContent = "";
  }
}

function renderCategories(categories) {
  const allCats = ["All", ...categories];

  // Filter pills
  el.categoryFilters.innerHTML = "";
  for (const cat of allCats) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = `filter-pill${state.selectedCategory === cat ? " active" : ""}`;
    btn.textContent = cat;
    btn.addEventListener("click", () => {
      state.selectedCategory = cat;
      loadQuotes();
    });
    el.categoryFilters.appendChild(btn);
  }

  // Random dropdown (preserve current selection if still present)
  const prev = el.randomCategory.value || "All";
  el.randomCategory.innerHTML = "";
  for (const cat of allCats) {
    const opt = document.createElement("option");
    opt.value = cat;
    opt.textContent = cat === "All" ? "All categories" : cat;
    el.randomCategory.appendChild(opt);
  }
  el.randomCategory.value = allCats.includes(prev) ? prev : "All";
}

