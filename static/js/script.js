const state = { coffees: [], total: 0, q: "", cat: "All", sort: "default", user: null, authMode: "login", reviewRating: 5 };
const $ = (s) => document.querySelector(s);
const esc = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const img = (c) => c.image.startsWith("uploads/") ? `/static/${esc(c.image)}` : `/static/images/${esc(c.image)}`;

async function getJSON(url) {
  const r = await fetch(url);
  const d = await r.json();
  if (!r.ok || !d.success) throw new Error(d.error || "Request failed");
  return d;
}

async function loadCoffees() {
  try {
    const d = await getJSON("/api/coffees");
    state.coffees = d.coffees;
    state.total = d.total_votes;
    render();
  } catch (e) {
    $("#coffeeGrid").innerHTML = `<div class="col-12"><div class="alert alert-danger">Could not load coffees. Refresh the page to try again.</div></div>`;
  }
}

async function loadLeaderboard() {
  try {
    const d = await getJSON("/api/leaderboard");
    $("#leaderboardList").innerHTML = d.leaderboard.map((c) => `
      <div class="col-md-4"><div class="rank rank-${c.rank}">
        <span class="pos">${c.rank}</span><img src="${c.image.startsWith("uploads/") ? `/static/${esc(c.image)}` : `/static/images/${esc(c.image)}`}" alt="${esc(c.name)}">
        <div><strong>${esc(c.name)}</strong><div class="text-muted">${c.votes} votes</div></div>
      </div></div>`).join("");
  } catch (e) { $("#leaderboardList").innerHTML = `<p class="text-muted">Leaderboard unavailable right now.</p>`; }
}

function renderTop() {
  const top = [...state.coffees].sort((a, b) => b.votes - a.votes || a.name.localeCompare(b.name))[0];
  if (!top) return;
  $("#popularCard").innerHTML = `<img src="${img(top)}" alt="${esc(top.name)}"><div class="body">
    <span class="crown"><i class="fa-solid fa-crown me-1"></i>Most popular coffee</span>
    <h2 class="h3">${esc(top.name)}</h2><p class="text-muted mb-2">${esc(top.description)}</p>
    <div class="votes">${top.votes} votes</div></div>`;
  const cats = new Set(state.coffees.map((c) => c.category)).size;
  $("#stats").innerHTML = [
    ["fa-check-to-slot", state.total, "Total votes cast"],
    ["fa-mug-saucer", state.coffees.length, "Coffees to rate"],
    ["fa-layer-group", cats, "Categories"],
  ].map(([i, n, l]) => `<div class="col-md-4"><div class="stat"><i class="fa-solid ${i} text-muted mb-2"></i><div class="num">${n}</div><div class="lbl">${l}</div></div></div>`).join("");
}

function renderChips() {
  const cats = ["All", ...new Set(state.coffees.map((c) => c.category))];
  $("#categories").innerHTML = cats.map((c) => `<button class="chip ${c === state.cat ? "active" : ""}" data-cat="${esc(c)}">${esc(c)}</button>`).join("");
}

function renderGrid(flashId) {
  let list = state.coffees.filter((c) =>
    (state.cat === "All" || c.category === state.cat) &&
    (c.name + " " + c.description + " " + c.category).toLowerCase().includes(state.q));
  if (state.sort === "popular") list.sort((a, b) => b.votes - a.votes || a.name.localeCompare(b.name));
  if (state.sort === "name") list.sort((a, b) => a.name.localeCompare(b.name));
  $("#resultCount").textContent = `${list.length} of ${state.coffees.length} coffees`;
  $("#coffeeGrid").innerHTML = list.length ? list.map((c) => `
    <div class="col-sm-6 col-xl-4"><article class="coffee-card">
      <img src="${img(c)}" alt="${esc(c.name)}" loading="lazy">
      <div class="body">
        <span class="tag">${esc(c.category)}</span>
        <h3 class="h5 mt-1">${esc(c.name)}</h3><p>${esc(c.description)}</p>
        <div class="rating-row mb-3" title="${Number(c.average_rating).toFixed(1)} average rating">
          <span class="stars">${"★".repeat(Math.round(c.average_rating))}<span class="muted-stars">${"★".repeat(5 - Math.round(c.average_rating))}</span></span>
          <span class="small text-muted">${Number(c.average_rating).toFixed(1)} (${c.review_count})</span>
        </div>
        <div class="d-flex justify-content-between align-items-center">
          <span class="votes ${c.id === flashId ? "bump" : ""}"><i class="fa-solid fa-heart me-1 text-muted small"></i>${c.votes}</span>
          <div class="d-flex gap-2">
            <button class="btn btn-outline-secondary favorite-btn ${c.favorite ? "active" : ""}" data-id="${c.id}" aria-label="${c.favorite ? "Remove from favorites" : "Add to favorites"}"><i class="fa-${c.favorite ? "solid" : "regular"} fa-heart"></i></button>
            <button class="btn btn-outline-secondary review-btn" data-id="${c.id}" title="Write a review"><i class="fa-solid fa-star"></i></button>
            <button class="btn btn-roast vote-btn" data-id="${c.id}"><span class="spinner-border spinner-border-sm me-1 d-none" aria-hidden="true"></span>Vote</button>
          </div>
        </div>
      </div></article></div>`).join("")
    : `<div class="col-12 text-center text-muted py-5">No coffees match your search. Clear the search or choose All.</div>`;
}

function render(flashId) { renderTop(); renderChips(); renderGrid(flashId); }

function toast(msg, type = "success") {
  const el = document.createElement("div");
  el.className = `toast align-items-center ${type === "danger" ? "text-bg-danger" : ""}`;
  el.setAttribute("role", "status");
  el.innerHTML = `<div class="d-flex"><div class="toast-body"><i class="fa-solid ${type === "danger" ? "fa-triangle-exclamation" : "fa-circle-check"} me-2"></i>${esc(msg)}</div>
    <button class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button></div>`;
  $("#toasts").appendChild(el);
  el.addEventListener("hidden.bs.toast", () => el.remove());
  new bootstrap.Toast(el, { delay: 3000 }).show();
}

async function vote(id, btn) {
  btn.disabled = true;
  btn.querySelector(".spinner-border").classList.remove("d-none");
  try {
    const r = await fetch(`/vote/${id}`, { method: "POST", headers: { Accept: "application/json" } });
    const d = await r.json();
    if (!r.ok || !d.success) throw new Error(d.error || "Vote failed");
    const c = state.coffees.find((x) => x.id === id);
    if (c) c.votes = d.votes;
    state.total = d.total_votes;
    render(id);
    loadLeaderboard();
    toast(`Vote saved! ${d.name} now has ${d.votes} votes.`);
  } catch (e) {
    toast(e.message === "Failed to fetch" ? "Network error. Check your connection and try again." : e.message, "danger");
    btn.disabled = false;
    btn.querySelector(".spinner-border").classList.add("d-none");
  }
}

async function loadAuth() {
  try {
    const d = await getJSON("/api/auth/me");
    state.user = d.user;
    syncAuth();
  } catch (_) {}
}

function syncAuth() {
  const signedIn = Boolean(state.user);
  $("#authSignedIn").classList.toggle("d-none", !signedIn);
  $("#authForm").classList.toggle("d-none", signedIn);
  $("#authModeButton").classList.toggle("d-none", signedIn);
  $("#accountName").textContent = state.user ? state.user.username : "";
  $("#accountButton").textContent = signedIn ? state.user.username : "Sign in";
  $("#adminNav").classList.toggle("d-none", !(signedIn && state.user.is_admin));
  if (signedIn && state.user.is_admin) loadAnalytics();
}

$("#authModeButton").addEventListener("click", () => {
  state.authMode = state.authMode === "login" ? "register" : "login";
  $("#accountTitle").textContent = state.authMode === "login" ? "Sign in" : "Create account";
  $("#authSubmit").textContent = state.authMode === "login" ? "Sign in" : "Create account";
  $("#authModeButton").textContent = state.authMode === "login" ? "Create an account" : "Sign in instead";
});

$("#authForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const endpoint = state.authMode === "login" ? "/api/auth/login" : "/api/auth/register";
  try {
    const r = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: $("#authUsername").value,
        password: $("#authPassword").value,
      }),
    });
    const d = await r.json();
    if (!r.ok || !d.success) throw new Error(d.error || "Authentication failed");
    state.user = d.user;
    syncAuth();
    loadCoffees();
    bootstrap.Modal.getInstance($("#accountModal")).hide();
    toast(state.authMode === "login" ? "Welcome back!" : "Account created!");
  } catch (e) { toast(e.message, "danger"); }
});

$("#logoutButton").addEventListener("click", async () => {
  await fetch("/api/auth/logout", { method: "POST" });
  state.user = null;
  syncAuth();
  loadCoffees();
  bootstrap.Modal.getInstance($("#accountModal")).hide();
});

async function toggleFavorite(id, btn) {
  try {
    const r = await fetch(`/api/coffees/${id}/favorite`, { method: "POST" });
    const d = await r.json();
    if (!r.ok || !d.success) throw new Error(d.error || "Could not update favorite");
    const coffee = state.coffees.find((c) => c.id === id);
    if (coffee) coffee.favorite = d.favorite;
    btn.classList.toggle("active", d.favorite);
    btn.innerHTML = `<i class="fa-${d.favorite ? "solid" : "regular"} fa-heart"></i>`;
  } catch (e) { toast(e.message, "danger"); }
}

function renderStars() {
  $("#starPicker").innerHTML = [1, 2, 3, 4, 5].map((n) =>
    `<button type="button" class="star-button ${n <= state.reviewRating ? "active" : ""}" data-rating="${n}" aria-label="${n} star${n === 1 ? "" : "s"}"><i class="fa-solid fa-star"></i></button>`
  ).join("");
}

$("#starPicker").addEventListener("click", (e) => {
  const star = e.target.closest(".star-button");
  if (!star) return;
  state.reviewRating = Number(star.dataset.rating);
  renderStars();
});

$("#saveReviewButton").addEventListener("click", async () => {
  const id = Number($("#reviewCoffeeId").value);
  const comment = $("#reviewComment").value.trim();
  try {
    const r = await fetch(`/api/coffees/${id}/reviews`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rating: state.reviewRating, comment }),
    });
    const d = await r.json();
    if (!r.ok || !d.success) throw new Error(d.error || "Could not save review");
    bootstrap.Modal.getInstance($("#reviewModal")).hide();
    toast("Review saved!");
    loadCoffees();
  } catch (e) { toast(e.message, "danger"); }
});

async function loadAnalytics() {
  try {
    const d = await getJSON("/api/admin/analytics");
    const a = d.analytics;
    $("#analytics").innerHTML = [
      ["fa-user-group", a.total_users, "Users"],
      ["fa-star", a.total_reviews, "Reviews"],
      ["fa-mug-hot", state.coffees.length, "Coffees"],
    ].map(([icon, value, label]) => `<div class="col-md-4"><div class="stat"><i class="fa-solid ${icon}"></i><div class="num">${value}</div><div class="lbl">${label}</div></div></div>`).join("");
    $("#adminCoffeeTable").innerHTML = state.coffees.map((c) => `
      <tr><td><strong>${esc(c.name)}</strong></td><td>${esc(c.category)}</td><td>${c.votes}</td>
      <td class="text-end"><button class="btn btn-sm btn-outline-secondary edit-coffee" data-id="${c.id}">Edit</button>
      <button class="btn btn-sm btn-outline-danger delete-coffee ms-1" data-id="${c.id}">Delete</button></td></tr>`).join("");
  } catch (e) { toast(e.message, "danger"); }
}

$("#coffeeForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = new FormData();
  const id = $("#coffeeId").value;
  form.append("name", $("#coffeeName").value);
  form.append("description", $("#coffeeDescription").value);
  form.append("category", $("#coffeeCategory").value);
  if (id) form.append("id", id);
  const file = $("#coffeeImage").files[0];
  if (file) form.append("image_file", file);
  try {
    const r = await fetch("/api/admin/coffees", { method: id ? "PUT" : "POST", body: form });
    const d = await r.json();
    if (!r.ok || !d.success) throw new Error(d.error || "Could not save coffee");
    $("#coffeeForm").reset();
    $("#coffeeId").value = "";
    $("#coffeeSaveButton").textContent = "Add coffee";
    toast(id ? "Coffee updated!" : "Coffee added!");
    await loadCoffees();
    loadAnalytics();
  } catch (e) { toast(e.message, "danger"); }
});

document.addEventListener("click", (e) => {
  const v = e.target.closest(".vote-btn");
  if (v) return vote(Number(v.dataset.id), v);
  const fav = e.target.closest(".favorite-btn");
  if (fav) return toggleFavorite(Number(fav.dataset.id), fav);
  const review = e.target.closest(".review-btn");
  if (review) {
    if (!state.user) {
      bootstrap.Modal.getOrCreateInstance($("#accountModal")).show();
      toast("Sign in before leaving a review.", "danger");
      return;
    }
    $("#reviewCoffeeId").value = review.dataset.id;
    state.reviewRating = 5;
    $("#reviewComment").value = "";
    renderStars();
    bootstrap.Modal.getOrCreateInstance($("#reviewModal")).show();
  }
  const edit = e.target.closest(".edit-coffee");
  if (edit) {
    const c = state.coffees.find((item) => item.id === Number(edit.dataset.id));
    if (!c) return;
    $("#coffeeId").value = c.id;
    $("#coffeeName").value = c.name;
    $("#coffeeDescription").value = c.description;
    $("#coffeeCategory").value = c.category;
    $("#coffeeSaveButton").textContent = "Update coffee";
  }
  const remove = e.target.closest(".delete-coffee");
  if (remove && window.confirm("Delete this coffee and its reviews?")) {
    fetch(`/api/admin/coffees/${remove.dataset.id}`, { method: "DELETE" })
      .then((r) => r.json())
      .then(async (d) => {
        if (!d.success) throw new Error(d.error || "Could not delete coffee");
        toast("Coffee deleted!");
        await loadCoffees();
        loadAnalytics();
      })
      .catch((e) => toast(e.message, "danger"));
  }
  const ch = e.target.closest(".chip");
  if (ch) { state.cat = ch.dataset.cat; renderChips(); renderGrid(); }
});
$("#search").addEventListener("input", (e) => { state.q = e.target.value.trim().toLowerCase(); renderGrid(); });
$("#sort").addEventListener("change", (e) => { state.sort = e.target.value; renderGrid(); });

const themeBtn = $("#themeToggle");
function syncThemeIcon() {
  const dark = document.documentElement.getAttribute("data-bs-theme") === "dark";
  themeBtn.innerHTML = `<i class="fa-solid ${dark ? "fa-sun" : "fa-moon"}"></i>`;
}
themeBtn.addEventListener("click", () => {
  const next = document.documentElement.getAttribute("data-bs-theme") === "dark" ? "light" : "dark";
  document.documentElement.setAttribute("data-bs-theme", next);
  try { localStorage.setItem("theme", next); } catch (_) {}
  syncThemeIcon();
});
syncThemeIcon();
renderStars();
loadAuth();
loadCoffees();
loadLeaderboard();
