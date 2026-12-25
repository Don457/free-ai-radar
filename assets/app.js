"use strict";
const state = { tools: [], cats: [], cat: "all", q: "", nocard: false, expiring: false };

function daysUntil(dateStr) {
  if (!dateStr) return Infinity;
  const ms = new Date(dateStr + "T23:59:59") - new Date();
  return Math.ceil(ms / 86400000);
}

function catName(id) {
  const c = state.cats.find((x) => x.id === id);
  return c ? c.en + " / " + c.zh : id;
}

function renderCats() {
  const box = document.getElementById("cats");
  box.innerHTML = "";
  const all = [{ id: "all", en: "All", zh: "全部" }, ...state.cats];
  for (const c of all) {
    const b = document.createElement("button");
    b.textContent = c.en + " / " + c.zh;
    b.className = state.cat === c.id ? "active" : "";
    b.onclick = () => { state.cat = c.id; renderCats(); render(); };
    box.appendChild(b);
  }
}

function matches(t) {
  if (state.cat !== "all" && t.category !== state.cat) return false;
  if (state.nocard && !t.no_card) return false;
  if (state.expiring && !(daysUntil(t.expiry) <= 14)) return false;
  if (state.q) {
    const hay = (t.name + " " + t.quota + " " + t.quota_zh + " " + catName(t.category)).toLowerCase();
    if (!hay.includes(state.q.toLowerCase())) return false;
  }
  return true;
}

function render() {
  const grid = document.getElementById("grid");
  const list = state.tools.filter(matches)
    .sort((a, b) => daysUntil(a.expiry) - daysUntil(b.expiry));
  document.getElementById("count").textContent =
    list.length + " tools / 个工具";
  document.getElementById("empty").hidden = list.length > 0;
  grid.innerHTML = "";
  for (const t of list) {
    const d = daysUntil(t.expiry);
    const card = document.createElement("article");
    card.className = "card";
    const expiryBadge = !t.expiry ? ""
      : d < 0 ? `<span class="badge expired">Expired ${t.expiry} / 已过期</span>`
      : d <= 14 ? `<span class="badge warn">Expires ${t.expiry} (${d}d) / 即将到期</span>`
      : `<span class="badge">Until ${t.expiry}</span>`;
    card.innerHTML = `
      <h2></h2>
      <div class="badges">
        <span class="badge">${catName(t.category)}</span>
        ${t.no_card ? '<span class="badge ok">No card / 免绑卡</span>' : '<span class="badge warn">Card may be required / 可能需绑卡</span>'}
        ${expiryBadge}
      </div>
      <p class="quota"></p>
      <p class="quota-zh"></p>
      <p class="claim"></p>
      <p class="claim-zh"></p>
      <a target="_blank" rel="noopener noreferrer">Official site / 官网 →</a>`;
    card.querySelector("h2").textContent = t.name;
    card.querySelector(".quota").textContent = t.quota;
    card.querySelector(".quota-zh").textContent = t.quota_zh;
    card.querySelector(".claim").textContent = t.claim;
    card.querySelector(".claim-zh").textContent = t.claim_zh;
    card.querySelector("a").href = t.url;
    grid.appendChild(card);
  }
}

async function init() {
  const res = await fetch("data/tools.json");
  const data = await res.json();
  state.tools = data.tools;
  state.cats = data.categories;
  document.getElementById("updated").textContent =
    "Data updated / 数据更新：" + data.updated;
  renderCats();
  render();
}

document.getElementById("search").addEventListener("input", (e) => {
  state.q = e.target.value.trim(); render();
});
document.getElementById("nocard").addEventListener("change", (e) => {
  state.nocard = e.target.checked; render();
});
document.getElementById("expiring").addEventListener("change", (e) => {
  state.expiring = e.target.checked; render();
});

init();
