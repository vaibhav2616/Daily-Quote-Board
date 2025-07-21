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

function renderQuotes(quotes) {
  el.quoteCount.textContent = String(quotes.length);
  el.quotesList.innerHTML = "";

  if (quotes.length === 0) {
    const empty = document.createElement("p");
    empty.className = "hint";
    empty.textContent = "No quotes match your filter. Add one on the left!";
    el.quotesList.appendChild(empty);
    return;
  }

  for (const q of quotes) {
    const item = document.createElement("article");
    item.className = "quote-item";

    const quoteText = document.createElement("p");
    quoteText.className = "quote-text";
    quoteText.textContent = `"${q.text}"`;

    const footer = document.createElement("div");
    footer.className = "quote-footer";

    const meta = document.createElement("span");
    meta.textContent = `${q.author} • ${q.category}`;

    const actions = document.createElement("div");
    actions.className = "quote-actions";

    const likeBtn = document.createElement("button");
    likeBtn.type = "button";
    likeBtn.className = "like-btn";
    likeBtn.textContent = `♥ ${q.likes}`;
    likeBtn.addEventListener("click", async () => {
      await apiRequest(`/api/quotes/${q.id}/like`, { method: "POST" });
      await loadQuotes();
      await checkHealth();
    });

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "btn btn-danger";
    delBtn.textContent = "Delete";
    delBtn.addEventListener("click", async () => {
      await apiRequest(`/api/quotes/${q.id}`, { method: "DELETE" });
      await loadQuotes();
      await checkHealth();
    });

    actions.append(likeBtn, delBtn);
    footer.append(meta, actions);
    item.append(quoteText, footer);
    el.quotesList.appendChild(item);
  }
}

async function loadQuotes() {
  const params = new URLSearchParams();
  if (state.selectedCategory !== "All") {
    params.set("category", state.selectedCategory);
  }
  if (state.search.trim()) {
    params.set("search", state.search.trim());
  }
  const qs = params.toString() ? `?${params.toString()}` : "";
  const data = await apiRequest(`/api/quotes${qs}`);
  renderCategories(data.categories);
  renderQuotes(data.quotes);
}

el.quoteForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  el.formFeedback.textContent = "";
  el.formFeedback.className = "feedback";

  const payload = {
    text: el.quoteText.value,
    author: el.quoteAuthor.value,
    category: el.quoteCategory.value,
  };

  try {
    await apiRequest("/api/quotes", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    el.quoteForm.reset();
    el.formFeedback.textContent = "Quote published!";
    el.formFeedback.classList.add("ok");
    state.selectedCategory = "All";
    await loadQuotes();
    await checkHealth();
  } catch (err) {
    el.formFeedback.textContent = err.message;
    el.formFeedback.classList.add("error");
  }
});

el.surpriseBtn.addEventListener("click", loadRandomQuote);
el.searchInput.addEventListener("input", () => {
  state.search = el.searchInput.value;
  loadQuotes();
});
el.clearLogBtn.addEventListener("click", () => {
  el.apiLog.innerHTML = "";
});

// Initialize page
(async function init() {
  await checkHealth();
  await loadQuotes();
  await loadRandomQuote();
})();
