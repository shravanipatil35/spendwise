"use strict";

const CURRENCY = "₹";
const $ = (id) => document.getElementById(id);
const money = (n) =>
  CURRENCY +
  Number(n).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// Local date (not UTC) so the default is right early in the morning in India.
const today = () =>
  new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 10);

async function api(path, options) {
  const res = await fetch(
    "/api" + path,
    Object.assign({ headers: { "Content-Type": "application/json" } }, options)
  );
  let body = null;
  try {
    body = await res.json();
  } catch (_) {
    /* 204 No Content has no body */
  }
  if (!res.ok) {
    const err = new Error((body && body.error) || res.statusText || "Request failed");
    err.fields = body && body.fields;
    throw err;
  }
  return body;
}

function setStatus(ok, text) {
  const pill = $("api-pill");
  pill.textContent = text;
  pill.className = "pill " + (ok ? "pill-ok" : "pill-bad");
}

async function refreshStatus() {
  try {
    const [info] = await Promise.all([api("/info"), api("/ready")]);
    setStatus(true, "API + database healthy");
    $("served-by").textContent =
      "served by " + info.hostname + " · v" + info.version + " · " + info.environment;
  } catch (_) {
    setStatus(false, "API unavailable");
    $("served-by").textContent = "";
  }
}

async function loadCategories() {
  const cats = await api("/categories");
  const form = $("category");
  const filter = $("filter");
  filter.append(new Option("All categories", ""));
  for (const c of cats) {
    form.append(new Option(c, c));
    filter.append(new Option(c, c));
  }
  form.value = "Food";
}

function renderList(items) {
  const list = $("expense-list");
  list.replaceChildren();
  $("empty").hidden = items.length > 0;

  for (const item of items) {
    const li = document.createElement("li");

    const left = document.createElement("div");
    const title = document.createElement("div");
    title.className = "title";
    title.textContent = item.title;
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = item.category + " · " + item.spent_on;
    left.append(title, meta);

    const amount = document.createElement("div");
    amount.className = "amount";
    amount.textContent = money(item.amount);

    const del = document.createElement("button");
    del.className = "del";
    del.type = "button";
    del.title = "Delete";
    del.textContent = "×";
    del.addEventListener("click", async () => {
      del.disabled = true;
      try {
        await api("/expenses/" + item.id, { method: "DELETE" });
        await refreshData();
      } catch (err) {
        alert("Could not delete: " + err.message);
        del.disabled = false;
      }
    });

    li.append(left, amount, del);
    list.append(li);
  }
}

function renderSummary(s) {
  $("stat-total").textContent = money(s.total);
  $("stat-count").textContent = s.count;
  $("stat-top").textContent = s.by_category.length ? s.by_category[0].category : "–";

  const box = $("breakdown");
  box.replaceChildren();
  if (!s.by_category.length) {
    const p = document.createElement("p");
    p.className = "muted";
    p.textContent = "Nothing to show yet.";
    box.append(p);
    return;
  }
  const max = Math.max(...s.by_category.map((c) => c.total));
  for (const c of s.by_category) {
    const wrap = document.createElement("div");

    const head = document.createElement("div");
    head.className = "bar-head";
    const name = document.createElement("span");
    name.textContent = c.category + " (" + c.count + ")";
    const val = document.createElement("span");
    val.textContent = money(c.total);
    head.append(name, val);

    const track = document.createElement("div");
    track.className = "track";
    const fill = document.createElement("div");
    fill.className = "fill";
    track.append(fill);
    wrap.append(head, track);
    box.append(wrap);
    requestAnimationFrame(() => (fill.style.width = (c.total / max) * 100 + "%"));
  }
}

async function refreshData() {
  const category = $("filter").value;
  const query = category ? "?category=" + encodeURIComponent(category) : "";
  try {
    const [items, summary] = await Promise.all([api("/expenses" + query), api("/summary")]);
    renderList(items);
    renderSummary(summary);
  } catch (err) {
    setStatus(false, "API unavailable");
  }
}

$("expense-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = $("form-error");
  const button = event.submitter || event.target.querySelector("button[type=submit]");
  error.hidden = true;
  button.disabled = true;
  try {
    await api("/expenses", {
      method: "POST",
      body: JSON.stringify({
        title: $("title").value,
        amount: $("amount").value,
        category: $("category").value,
        spent_on: $("spent_on").value,
      }),
    });
    $("title").value = "";
    $("amount").value = "";
    $("title").focus();
    await refreshData();
  } catch (err) {
    error.textContent = err.fields ? Object.values(err.fields).join(" · ") : err.message;
    error.hidden = false;
  } finally {
    button.disabled = false;
  }
});

$("filter").addEventListener("change", refreshData);

(async function start() {
  $("spent_on").value = today();
  await refreshStatus();
  try {
    await loadCategories();
  } catch (_) {
    /* API down: the status pill already says so */
  }
  await refreshData();
  setInterval(refreshStatus, 10000);
})();
