const PAGE_SIZE = 60;
const SAVED_KEY = "onenomad-saved-v1";
const IDB_NAME = "onenomad-db";
const IDB_STORE = "prefs";
const IDB_KEY = "saved-urls";
const SVG_NS = "http://www.w3.org/2000/svg";
const GLOW = ["#0F766E","#0284C7","#4F46E5","#B45309","#BE123C","#2F5D46","#0369A1","#334155"];
const COLLECTIONS = [
  { title: "AI Coding & Agents", desc: "Top coding assistants, local LLM runtimes, and orchestration tools.", match: x => x.c === "Artificial Intelligence" },
  { title: "Self-Hosted & Open Source", desc: "Own your stack with free, privacy-first alternatives to SaaS.", match: x => x.c === "Open Source" },
  { title: "Privacy & Security Toolkit", desc: "VPNs, encrypted tools, OSINT, and data-broker removal.", match: x => x.c === "Privacy" },
  { title: "Money & careers", desc: "Budgeting, financial markets and business resources.", match: x => x.tp === "Money, Business & Careers" },
  { title: "Indie Maker & Dev Stack", desc: "Editors, cloud backends, UI kits, and developer essentials.", match: x => x.c === "App and Web Development" },
  { title: "Travel Smart", desc: "Flight alerts, rail routes, lounges, and live trackers.", match: x => x.tp === "Travel, Transit & Weather" },
];

let allItems = [], diverseItems = [], topics = [], filtered = [], shown = PAGE_SIZE;
let viewTab = "directory", activeTopic = "", activeCat = "", activeSub = "", activeSort = "diverse", activeQ = "";
let savedSet = new Set(), curIdx = 0, curTab = "overview", cmdSel = 0, cmdResults = [];
try { const r = JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"); if (Array.isArray(r)) savedSet = new Set(r); } catch (_) {}

const meta = document.querySelector('meta[name="color-scheme"]');
const mq = matchMedia("(prefers-color-scheme: dark)");
const reducedMotionMQ = matchMedia("(prefers-reduced-motion: reduce)");

function withViewTransition(fn) {
  if (document.startViewTransition && !reducedMotionMQ.matches) {
    return document.startViewTransition(fn);
  }
  fn();
  return null;
}

document.getElementById("themeBtn").addEventListener("click", () => {
  const dark = meta.content === "dark" || (meta.content === "light dark" && mq.matches);
  const target = dark ? "light" : "dark";
  meta.content = target;
  try { localStorage.setItem("color-scheme", target); } catch (_) {}
  toast(target === "dark" ? "Dark mode" : "Light mode");
});

const toastEl = document.getElementById("toast");
let toastT;
function toast(m, actionLabel, onAction) {
  toastEl.replaceChildren();
  const span = document.createElement("span");
  span.textContent = m;
  toastEl.appendChild(span);
  if (actionLabel && typeof onAction === "function") {
    const b = document.createElement("button");
    b.type = "button";
    b.textContent = actionLabel;
    b.onclick = () => { toastEl.classList.remove("show"); onAction(); };
    toastEl.appendChild(b);
  }
  toastEl.classList.add("show");
  clearTimeout(toastT);
  if (!actionLabel) toastT = setTimeout(() => toastEl.classList.remove("show"), 1800);
}

const colorOf = (s) => GLOW[[...s].reduce((a, c) => a + c.charCodeAt(0), 0) % GLOW.length];

// IndexedDB Bookmark Sync (mirrors savedSet with localStorage fallback)
function openIdb() {
  return new Promise((resolve, reject) => {
    if (!("indexedDB" in window)) return reject(new Error("no-idb"));
    const req = indexedDB.open(IDB_NAME, 1);
    req.onupgradeneeded = () => {
      const db = req.result;
      if (!db.objectStoreNames.contains(IDB_STORE)) db.createObjectStore(IDB_STORE);
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}
async function idbWriteSaved(list) {
  try {
    const db = await openIdb();
    const tx = db.transaction(IDB_STORE, "readwrite");
    tx.objectStore(IDB_STORE).put(list, IDB_KEY);
  } catch (_) {}
}
async function idbReadSaved() {
  try {
    const db = await openIdb();
    return await new Promise((resolve) => {
      const tx = db.transaction(IDB_STORE, "readonly");
      const req = tx.objectStore(IDB_STORE).get(IDB_KEY);
      req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : null);
      req.onerror = () => resolve(null);
    });
  } catch (_) {
    return null;
  }
}

const savePersist = () => {
  const list = [...savedSet];
  try { localStorage.setItem(SAVED_KEY, JSON.stringify(list)); } catch (_) {}
  idbWriteSaved(list);
  document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
};

// Crisp color-tinted SVG monogram badge (zero external requests, instant LCP, offline-ready)
function makeFav(it, size = 38) {
  const d = document.createElement("div");
  d.className = "fav";
  d.style.width = d.style.height = `${size}px`;
  const baseColor = colorOf(it.h || it.c || it.t || "?");
  d.style.background = `color-mix(in srgb, ${baseColor} 14%, var(--bg))`;
  d.style.borderColor = `color-mix(in srgb, ${baseColor} 28%, var(--line))`;
  d.style.color = baseColor;

  const label = (it.t || it.h || "?").replace(/[^A-Za-z0-9]/g, "").slice(0, 2).toUpperCase() || "?";
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 38 38");
  svg.setAttribute("aria-hidden", "true");
  const txt = document.createElementNS(SVG_NS, "text");
  txt.setAttribute("x", "19");
  txt.setAttribute("y", "19");
  txt.setAttribute("text-anchor", "middle");
  txt.setAttribute("dominant-baseline", "central");
  txt.setAttribute("fill", "currentColor");
  txt.setAttribute("font-family", "Inter, -apple-system, BlinkMacSystemFont, sans-serif");
  txt.setAttribute("font-weight", "700");
  txt.setAttribute("font-size", label.length > 1 ? "13" : "15");
  txt.setAttribute("letter-spacing", "-0.03em");
  txt.textContent = label;
  svg.appendChild(txt);
  d.appendChild(svg);
  return d;
}

function roundRobin(items) {
  const b = new Map();
  items.forEach(x => { if (!b.has(x.c)) b.set(x.c, []); b.get(x.c).push(x); });
  const qs = [...b.values()], out = []; let i = 0;
  while (out.length < items.length) {
    let any = false;
    for (const q of qs) { if (i < q.length) { out.push(q[i]); any = true; } }
    if (!any) break; i++;
  }
  return out;
}

function syncURL() {
  const p = new URLSearchParams();
  if (activeQ) p.set("q", activeQ);
  if (activeTopic) p.set("topic", activeTopic);
  if (activeCat) p.set("cat", activeCat);
  if (activeSub) p.set("sub", activeSub);
  if (activeSort !== "diverse") p.set("sort", activeSort);
  if (viewTab === "saved") p.set("view", "saved");
  else if (viewTab === "collections") p.set("view", "collections");
  const qs = p.toString();
  history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
}

function readURL() {
  const p = new URLSearchParams(location.search);
  if (p.get("q")) { activeQ = p.get("q"); document.getElementById("heroQ").value = activeQ; }
  if (p.get("topic")) activeTopic = p.get("topic");
  if (p.get("cat")) activeCat = p.get("cat");
  if (p.get("sub")) activeSub = p.get("sub");
  if (p.get("sort")) { activeSort = p.get("sort"); document.getElementById("sortSelect").value = activeSort; }
  if (p.get("view") === "saved" || p.get("view") === "collections") viewTab = p.get("view");
}

function renderTopics() {
  const counts = new Map();
  allItems.forEach(x => counts.set(x.tp, (counts.get(x.tp) || 0) + 1));
  const el = document.getElementById("topicPills"); el.replaceChildren(); jump.replaceChildren();
  [["", allItems.length], ...topics.map(t => [t, counts.get(t) || 0])].forEach(([tp, cnt]) => {
    const b = document.createElement("button"); b.type = "button";
    b.className = "cpill" + (tp === activeTopic ? " active" : "");
    const n = document.createElement("span"); n.textContent = tp || "All";
    const c = document.createElement("span"); c.className = "cnt"; c.textContent = cnt.toLocaleString();
    b.append(n, c);
    b.onclick = () => withViewTransition(() => {
      activeTopic = tp; activeCat = ""; activeSub = "";
      renderTopics(); populateCats(); populateSubs(); apply();
    });
    const selected = b.classList.contains("active");
    b.setAttribute("aria-pressed", String(selected));
    jump.add(new Option(n.textContent + " (" + c.textContent + ")", n.textContent, false, selected));
    el.appendChild(b);
  });
}

function populateCats() {
  const pool = activeTopic ? allItems.filter(x => x.tp === activeTopic) : allItems;
  const cats = [...new Set(pool.map(x => x.c))].sort();
  const sel = document.getElementById("catSelect"); sel.replaceChildren();
  const o0 = document.createElement("option"); o0.value = ""; o0.textContent = `All categories (${cats.length})`; sel.appendChild(o0);
  cats.forEach(c => { const o = document.createElement("option"); o.value = c; o.textContent = c; sel.appendChild(o); });
  if (!cats.includes(activeCat)) activeCat = "";
  sel.value = activeCat;
}

function populateSubs() {
  const wrap = document.getElementById("subWrap"), sel = document.getElementById("subSelect");
  if (!activeCat) { wrap.hidden = true; activeSub = ""; return; }
  const subs = [...new Set(allItems.filter(x => x.c === activeCat && x.s).map(x => x.s))].sort();
  if (subs.length <= 1) { wrap.hidden = true; activeSub = ""; return; }
  sel.replaceChildren();
  const o0 = document.createElement("option"); o0.value = ""; o0.textContent = `All (${subs.length})`; sel.appendChild(o0);
  subs.forEach(s => { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); });
  if (!subs.includes(activeSub)) activeSub = "";
  sel.value = activeSub; wrap.hidden = false;
}

function renderCollections() {
  const el = document.getElementById("colGrid"); el.replaceChildren();
  COLLECTIONS.forEach(col => {
    const cnt = allItems.filter(col.match).length;
    const b = document.createElement("button"); b.type = "button"; b.className = "col-card";
    const c = document.createElement("span"); c.className = "col-count"; c.textContent = `${cnt} ENTRIES`;
    const h = document.createElement("h3"); h.textContent = col.title;
    const p = document.createElement("p"); p.textContent = col.desc;
    b.append(c, h, p);
    b.onclick = () => withViewTransition(() => {
      activeQ = document.getElementById("heroQ").value = "";
      viewTab = "directory";
      document.querySelectorAll("[data-view-tab]").forEach(btn => btn.classList.toggle("active", btn.dataset.viewTab === "directory"));
      document.getElementById("collectionsSec").hidden = true;
      document.getElementById("dirWrap").hidden = false;
      document.getElementById("heroSec").hidden = false;
      if (col.title === "AI Coding & Agents") { activeCat = "Artificial Intelligence"; activeTopic = ""; }
      else if (col.title === "Self-Hosted & Open Source") { activeCat = "Open Source"; activeTopic = ""; }
      else if (col.title === "Privacy & Security Toolkit") { activeCat = "Privacy"; activeTopic = ""; }
      else if (col.title === "Indie Maker & Dev Stack") { activeCat = "App and Web Development"; activeTopic = ""; }
      else if (col.title === "Travel Smart") { activeTopic = "Travel, Transit & Weather"; activeCat = ""; }
      else { activeTopic = "Money, Business & Careers"; activeCat = ""; }
      activeSub = ""; renderTopics(); populateCats(); populateSubs(); apply();
    });
    el.appendChild(b);
  });
}

const jump = document.getElementById("jump");
const rail = document.querySelector(".pills");
jump.onchange = () => rail.children[jump.selectedIndex].click();

const pinKey = location.pathname + ":searches";
const pinButton = document.getElementById("pinSearch");
const shareButton = document.getElementById("shareView");
const shuffle = document.getElementById("shuffle");
let pins = [];
try {
  const stored = JSON.parse(localStorage.getItem(pinKey));
  if (Array.isArray(stored)) pins = stored.filter(x => typeof x === "string" && x.startsWith("?"));
} catch {}

function updateTools() {
  const query = location.search;
  const saved = viewTab === "saved";
  document.getElementById("heroQ").placeholder = saved ? "Search saved entries" : "Search links, tools and topics";
  document.getElementById("featured").hidden = saved || Boolean(query);
  document.getElementById("scope").textContent = saved ? "Saved" : activeCat || activeTopic || "All links";
  shareButton.hidden = saved;
  pinButton.hidden = saved || !query || pins.includes(query);
  shuffle.hidden = filtered.length < 2;
  const list = document.getElementById("pins");
  list.replaceChildren();
  for (const search of pins) {
    const chip = document.createElement("span");
    chip.className = "pin";
    const link = document.createElement("a");
    link.href = search;
    link.textContent = [...new URLSearchParams(search).values()].join(" · ");
    const remove = document.createElement("button");
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Forget search " + link.textContent);
    remove.onclick = () => storePins(pins.filter(x => x !== search));
    chip.append(link, remove);
    list.append(chip);
  }
}

function storePins(next) {
  try {
    localStorage.setItem(pinKey, JSON.stringify(next));
    pins = next;
    updateTools();
  } catch { toast("Browser storage unavailable"); }
}
pinButton.onclick = () => storePins([...pins, location.search]);
shareButton.onclick = async () => {
  try {
    await navigator.clipboard.writeText(location.href);
    toast("View link copied");
  } catch { toast("Copy the address from your browser"); }
};
shuffle.onclick = () => {
  for (let i = filtered.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [filtered[i], filtered[j]] = [filtered[j], filtered[i]];
  }
  render(true);
  toast("Shuffled this view once");
};

function apply() {
  const terms = activeQ.toLowerCase().trim().split(/\s+/).filter(Boolean);
  const base = activeSort === "diverse" ? diverseItems : allItems;
  filtered = base.filter(x => {
    if (viewTab === "saved" && !savedSet.has(x.u)) return false;
    if (activeTopic && x.tp !== activeTopic) return false;
    if (activeCat && x.c !== activeCat) return false;
    if (activeSub && x.s !== activeSub) return false;
    if (!terms.length) return true;
    const h = `${x.t} ${x.d} ${x.c} ${x.s} ${x.h} ${x.tp}`.toLowerCase();
    return terms.every(t => h.includes(t));
  });
  if (activeSort === "az") filtered.sort((a, b) => a.t.localeCompare(b.t));
  else if (activeSort === "za") filtered.sort((a, b) => b.t.localeCompare(a.t));
  else if (activeSort === "cat") filtered.sort((a, b) => a.c.localeCompare(b.c) || a.t.localeCompare(b.t));
  document.getElementById("clearQ").hidden = !activeQ;
  syncURL();
  render(true);
}

function render(reset = false) {
  updateTools();
  if (reset) shown = PAGE_SIZE;
  const slice = filtered.slice(0, shown);
  const grid = document.getElementById("grid"); grid.replaceChildren();
  if (!slice.length) {
    const div = document.createElement("div"); div.className = "empty";
    div.textContent = viewTab === "saved" && !savedSet.size
      ? "No saved links yet. Select ☆ to save it."
      : "No matching entries. Try a broader query or reset filters.";
    grid.appendChild(div);
  } else {
    const frag = document.createDocumentFragment();
    slice.forEach((it, idx) => {
      const card = document.createElement("article");
      const isS = savedSet.has(it.u);
      card.className = "card" + (isS ? " is-saved" : "");

      card.setAttribute("aria-label", `${it.t} — ${it.c}`);
      const head = document.createElement("div"); head.className = "card-head";
      head.appendChild(makeFav(it));
      const acts = document.createElement("div"); acts.className = "card-actions";
      const sb = document.createElement("button"); sb.type = "button";
      sb.className = "fab" + (isS ? " saved" : ""); sb.title = isS ? "Remove bookmark" : "Save"; sb.textContent = isS ? "★" : "☆";
      sb.onclick = e => {
        e.stopPropagation();
        if (savedSet.has(it.u)) { savedSet.delete(it.u); toast("Removed"); } else { savedSet.add(it.u); toast("Saved"); }
        savePersist();
        if (viewTab === "saved") apply();
        else {
          const n = savedSet.has(it.u);
          card.classList.toggle("is-saved", n);
          sb.title = n ? "Remove" : "Save";
          sb.setAttribute("aria-pressed", String(n));
          sb.className = "fab" + (n ? " saved" : "");
          sb.textContent = n ? "★" : "☆";
        }
      };
      const cb = document.createElement("button"); cb.type = "button"; cb.className = "fab"; cb.title = "Copy URL"; cb.textContent = "⧉";
      cb.onclick = async e => { e.stopPropagation(); try { await navigator.clipboard.writeText(it.u); toast("Copied link"); } catch (_) { toast(it.h); } };
      const vb = document.createElement("a"); vb.className = "fab"; vb.href = it.u; vb.target = "_blank"; vb.rel = "noopener noreferrer"; vb.title = "Visit site"; vb.innerHTML = '<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 16 16 4M5 4h11v11"/></svg>';
      vb.onclick = e => e.stopPropagation();
      sb.setAttribute("aria-label", "Save " + it.t);
      sb.setAttribute("aria-pressed", String(isS));
      cb.setAttribute("aria-label", "Copy link for " + it.t);
      vb.setAttribute("aria-label", "Visit " + it.t);
      acts.append(sb, cb, vb); head.appendChild(acts);

      const body = document.createElement("div"); body.className = "card-body";
      const h3 = document.createElement("h3");
      h3.className = "card-title";
      const titleButton = document.createElement("button");
      titleButton.className = "entry-title";
      titleButton.textContent = it.t;
      h3.append(titleButton);
      const p = document.createElement("p"); p.className = "card-desc"; p.textContent = it.d;
      body.append(h3, p);

      const metaEl = document.createElement("div"); metaEl.className = "card-meta";
      const tag = document.createElement("span"); tag.className = "pill-tag"; tag.textContent = it.c;
      const dom = document.createElement("span"); dom.className = "domain"; dom.textContent = it.h;
      metaEl.append(tag, dom);

      card.append(head, body, metaEl);
      card.onclick = () => openDetail(idx);
      frag.appendChild(card);
    });
    grid.appendChild(frag);
  }
  document.getElementById("countTxt").textContent = `${filtered.length.toLocaleString()} ${filtered.length === 1 ? "entry" : "entries"}`;
  document.getElementById("moreBtn").hidden = shown >= filtered.length;
  const hasF = Boolean(activeQ || activeTopic || activeCat || activeSub || activeSort !== "diverse");
  document.getElementById("resetBtn").hidden = !hasF;
  const savedTools = document.getElementById("savedTools");
  savedTools.hidden = viewTab !== "saved";
  document.getElementById("exportSavedBtn").hidden = !(viewTab === "saved" && savedSet.size > 0);
  document.getElementById("exportJsonBtn").hidden = !(viewTab === "saved" && savedSet.size > 0);
}

function openDetail(idx) {
  if (!filtered.length) return;
  curIdx = (idx + filtered.length) % filtered.length;
  const it = filtered[curIdx];
  document.getElementById("dVisit").href = it.u;
  const ds = document.getElementById("dSave");
  ds.textContent = savedSet.has(it.u) ? "Saved ★" : "Save ☆";
  ds.onclick = () => {
    if (savedSet.has(it.u)) savedSet.delete(it.u); else savedSet.add(it.u);
    savePersist(); openDetail(curIdx); render(false);
  };
  document.getElementById("dShare").onclick = async () => {
    if (navigator.share) {
      try { await navigator.share({ title: it.t, text: it.d || it.c, url: it.u }); return; } catch (_) {}
    }
    try { await navigator.clipboard.writeText(it.u); toast("Copied link to share"); } catch (_) { toast(it.h); }
  };
  renderTab(it);
  const dm = document.getElementById("detailModal");
  if (!dm.open) dm.showModal();
}

function renderTab(it) {
  const el = document.getElementById("tabContent"); el.replaceChildren();
  if (curTab === "overview") {
    const top = document.createElement("div"); top.style.cssText = "display:flex;align-items:center;gap:14px;margin-bottom:14px";
    top.appendChild(makeFav(it, 48));
    const tx = document.createElement("div");
    const h = document.createElement("h2"); h.id = "dTitle"; h.style.cssText = "margin:0;font-size:22px;letter-spacing:-.02em"; h.textContent = it.t;
    const dm = document.createElement("div"); dm.className = "domain"; dm.textContent = it.h;
    tx.append(h, dm); top.appendChild(tx);
    const p = document.createElement("p"); p.style.cssText = "color:var(--muted);font-size:15px;margin:0;text-wrap:pretty"; p.textContent = it.d;
    const kv = document.createElement("div"); kv.className = "kv";
    [["TOPIC", it.tp], ["CATEGORY", it.c], ["SUBSECTION", it.s || "—"], ["DOMAIN", it.h]].forEach(([k, v]) => {
      const c = document.createElement("div"); c.className = "kv-cell";
      const s = document.createElement("span"); s.textContent = k;
      const st = document.createElement("strong"); st.textContent = v;
      c.append(s, st); kv.appendChild(c);
    });
    el.append(top, p, kv);
  } else {
    const raw = curTab === "md" ? `- [${it.t}](${it.u}) — ${it.d}` : JSON.stringify(it, null, 2);
    const pre = document.createElement("pre"); pre.className = "m-pre"; pre.textContent = raw;
    const cb = document.createElement("button"); cb.type = "button"; cb.className = "cta"; cb.textContent = `Copy ${curTab.toUpperCase()}`;
    cb.onclick = async () => { try { await navigator.clipboard.writeText(raw); toast(`Copied ${curTab.toUpperCase()}`); } catch (_) {} };
    el.append(pre, cb);
  }
}

function setTab(t, animate = true) {
  const run = () => {
    viewTab = t;
    document.querySelectorAll("[data-view-tab]").forEach(b => b.classList.toggle("active", b.dataset.viewTab === t));
    document.getElementById("collectionsSec").hidden = t !== "collections";
    document.getElementById("dirWrap").hidden = t === "collections";
    document.getElementById("heroSec").hidden = t === "collections";
    if (t !== "collections") apply();
    else syncURL();
  };
  if (animate) withViewTransition(run); else run();
}

function openCmd() {
  const m = document.getElementById("cmdModal");
  document.getElementById("cmdInput").value = "";
  document.getElementById("cmdAiOut").hidden = true;
  renderCmd(""); m.showModal();
  document.getElementById("cmdInput").focus();
}
function renderCmd(val) {
  const t = val.toLowerCase().trim();
  cmdResults = allItems.filter(x => !t || `${x.t} ${x.c} ${x.h} ${x.d}`.toLowerCase().includes(t)).slice(0, 24);
  cmdSel = 0; drawCmd();
}
function drawCmd() {
  const list = document.getElementById("cmdList"); list.replaceChildren();
  cmdResults.forEach((it, i) => {
    const b = document.createElement("button"); b.type = "button"; b.className = "cmd-item" + (i === cmdSel ? " sel" : "");
    b.appendChild(makeFav(it, 30));
    const tx = document.createElement("div"); tx.style.minWidth = "0";
    const nm = document.createElement("div"); nm.style.cssText = "font-weight:600;font-size:13.5px"; nm.textContent = it.t;
    const sb = document.createElement("div"); sb.style.cssText = "font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis"; sb.textContent = `${it.c} · ${it.h}`;
    tx.append(nm, sb); b.appendChild(tx);
    b.onclick = () => { document.getElementById("cmdModal").close(); window.open(it.u, "_blank", "noopener,noreferrer"); };
    list.appendChild(b);
  });
}

// Built-in Browser AI Hook (hidden when LanguageModel is unsupported)
if ("LanguageModel" in window) {
  const aiBtn = document.getElementById("cmdAiBtn");
  const aiOut = document.getElementById("cmdAiOut");
  aiBtn.hidden = false;
  aiBtn.onclick = async () => {
    const q = document.getElementById("cmdInput").value.trim() || "What are the best picks here?";
    const ctx = cmdResults.slice(0, 12).map(x => `- ${x.t} (${x.c}): ${x.d}`).join("\n");
    aiOut.hidden = false;
    aiOut.textContent = "Thinking locally…";
    try {
      const session = await window.LanguageModel.create();
      const ans = await session.prompt(`Using only these One Nomad directory entries, concisely answer: "${q}"\n\n${ctx}`);
      aiOut.textContent = String(ans || "No answer generated.");
      if (typeof session.destroy === "function") session.destroy();
    } catch (err) {
      aiOut.textContent = "On-device AI unavailable right now.";
    }
  };
}

// WebMCP Adapter (4 read-only JSON-Schema tools)
const webMcpTools = [
  {
    name: "search_items",
    description: "Search One Nomad curated directory items by text query.",
    inputSchema: {
      type: "object",
      properties: {
        query: { type: "string", description: "Keywords to match against title, description, category, or domain." },
        limit: { type: "number", description: "Maximum results to return (default 10)." }
      },
      required: ["query"]
    },
    execute: async ({ query = "", limit = 10 } = {}) => {
      const terms = String(query).toLowerCase().trim().split(/\s+/).filter(Boolean);
      const max = Math.min(Math.max(Number(limit) || 10, 1), 50);
      return allItems.filter(x => {
        const h = `${x.t} ${x.d} ${x.c} ${x.s} ${x.h} ${x.tp}`.toLowerCase();
        return terms.every(t => h.includes(t));
      }).slice(0, max);
    }
  },
  {
    name: "filter_category",
    description: "List One Nomad items belonging to a specific category name.",
    inputSchema: {
      type: "object",
      properties: {
        category: { type: "string", description: "Exact or partial category name." },
        limit: { type: "number", description: "Maximum results to return (default 20)." }
      },
      required: ["category"]
    },
    execute: async ({ category = "", limit = 20 } = {}) => {
      const q = String(category).toLowerCase().trim();
      const max = Math.min(Math.max(Number(limit) || 20, 1), 100);
      return allItems.filter(x => x.c.toLowerCase().includes(q)).slice(0, max);
    }
  },
  {
    name: "get_saved_items",
    description: "Return all items currently bookmarked by the user in One Nomad.",
    inputSchema: { type: "object", properties: {} },
    execute: async () => allItems.filter(x => savedSet.has(x.u))
  },
  {
    name: "get_random_item",
    description: "Return a random curated entry from the current filtered list or full directory.",
    inputSchema: { type: "object", properties: {} },
    execute: async () => {
      const pool = filtered.length ? filtered : allItems;
      return pool.length ? pool[Math.floor(Math.random() * pool.length)] : null;
    }
  }
];
window.__ONENOMAD_TOOLS__ = webMcpTools;
try {
  const ctx = document.modelContext || navigator.modelContext;
  if (ctx && typeof ctx.registerTool === "function") {
    webMcpTools.forEach(tool => {
      try { ctx.registerTool(tool); } catch (_) {}
    });
  }
} catch (_) {}

document.querySelectorAll("[data-view-tab]").forEach(b => b.onclick = () => setTab(b.dataset.viewTab));
document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
  curTab = b.dataset.tab;
  document.querySelectorAll("[data-tab]").forEach(x => x.classList.toggle("active", x === b));
  renderTab(filtered[curIdx]);
});
document.getElementById("heroForm").onsubmit = e => { e.preventDefault(); activeQ = document.getElementById("heroQ").value; apply(); };
document.getElementById("heroQ").oninput = e => { activeQ = e.target.value; apply(); };
document.getElementById("clearQ").onclick = () => { activeQ = ""; document.getElementById("heroQ").value = ""; apply(); };
document.getElementById("catSelect").onchange = e => withViewTransition(() => { activeCat = e.target.value; activeSub = ""; populateSubs(); apply(); });
document.getElementById("subSelect").onchange = e => withViewTransition(() => { activeSub = e.target.value; apply(); });
document.getElementById("sortSelect").onchange = e => withViewTransition(() => { activeSort = e.target.value; apply(); });
document.getElementById("refineBtn").onclick = () => { const p = document.getElementById("refinePanel"); p.hidden = !p.hidden; document.getElementById("refineBtn").setAttribute("aria-expanded", String(!p.hidden)); };
document.getElementById("moreBtn").onclick = () => { shown += PAGE_SIZE; render(false); };
document.getElementById("resetBtn").onclick = () => withViewTransition(() => {
  activeQ = ""; activeTopic = ""; activeCat = ""; activeSub = ""; activeSort = "diverse";
  document.getElementById("heroQ").value = ""; document.getElementById("sortSelect").value = "diverse";
  renderTopics(); populateCats(); populateSubs(); apply();
});

// Saved tab export / import actions
document.getElementById("exportSavedBtn").onclick = async () => {
  const md = allItems.filter(x => savedSet.has(x.u)).map(x => `- [${x.t}](${x.u}) — ${x.d}`).join("\n");
  try { await navigator.clipboard.writeText(md); toast(`Copied ${savedSet.size} links as Markdown`); } catch (_) {}
};
document.getElementById("exportJsonBtn").onclick = () => {
  const data = JSON.stringify({ version: 1, exportedAt: new Date().toISOString(), urls: [...savedSet] }, null, 2);
  const blob = new Blob([data], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "onenomad-saved.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  toast(`Exported ${savedSet.size} bookmarks`);
};
document.getElementById("importJsonBtn").onclick = () => document.getElementById("importJsonInput").click();
document.getElementById("importJsonInput").onchange = async (e) => {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  try {
    const parsed = JSON.parse(await file.text());
    const urls = Array.isArray(parsed) ? parsed : (Array.isArray(parsed.urls) ? parsed.urls : []);
    let added = 0;
    urls.forEach(u => {
      if (typeof u === "string" && u.startsWith("https://") && !savedSet.has(u)) {
        savedSet.add(u);
        added++;
      }
    });
    savePersist();
    apply();
    toast(`Imported ${added} new ${added === 1 ? "bookmark" : "bookmarks"}`);
  } catch (_) {
    toast("Invalid JSON file");
  } finally {
    e.target.value = "";
  }
};

const setDens = (mode) => withViewTransition(() => {
  const g = document.getElementById("grid");
  g.classList.toggle("cols2", mode === "2");
  g.classList.toggle("list-view", mode === "list");
  document.getElementById("colCards").classList.toggle("active", mode !== "list");
  ["col2","col3","colList"].forEach(id => document.getElementById(id).classList.remove("active"));
  document.getElementById(mode === "2" ? "col2" : mode === "list" ? "colList" : "col3").classList.add("active");
});
document.getElementById("colCards").onclick = () => setDens("3");
document.getElementById("col2").onclick = () => setDens("2");
document.getElementById("col3").onclick = () => setDens("3");
document.getElementById("colList").onclick = () => setDens("list");
document.getElementById("prevBtn").onclick = () => openDetail(curIdx - 1);
document.getElementById("nextBtn").onclick = () => openDetail(curIdx + 1);
document.getElementById("dClose").onclick = () => document.getElementById("detailModal").close();
document.getElementById("detailModal").onclick = e => { if (e.target.id === "detailModal") e.target.close(); };
document.getElementById("surpriseBtn").onclick = () => openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
document.getElementById("cmdBtn").onclick = openCmd;
document.getElementById("mobileCmd").onclick = openCmd;
document.getElementById("cmdModal").onclick = e => { if (e.target.id === "cmdModal") e.target.close(); };
document.getElementById("cmdInput").oninput = e => renderCmd(e.target.value);
document.getElementById("cmdInput").onkeydown = e => {
  if (e.key === "ArrowDown") { e.preventDefault(); cmdSel = Math.min(cmdSel + 1, cmdResults.length - 1); drawCmd(); }
  else if (e.key === "ArrowUp") { e.preventDefault(); cmdSel = Math.max(cmdSel - 1, 0); drawCmd(); }
  else if (e.key === "Enter" && cmdResults[cmdSel]) { e.preventDefault(); document.getElementById("cmdModal").close(); window.open(cmdResults[cmdSel].u, "_blank", "noopener,noreferrer"); }
};

// Submit modal with duplicate checking
const subM = document.getElementById("submitModal"), subErr = document.getElementById("subErr");
document.getElementById("submitNavBtn").onclick = () => { subErr.hidden = true; subM.showModal(); };
document.getElementById("subClose").onclick = () => subM.close();
subM.onclick = e => { if (e.target === subM) subM.close(); };
function validateSub(fd) {
  const url = (fd.get("url") || "").trim();
  if (!url.startsWith("https://")) return "URL must start with https://";
  const norm = url.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase();
  const dup = allItems.find(x => x.u.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase() === norm);
  if (dup) return `Already listed in ${dup.c}: ${dup.t}`;
  return "";
}
document.getElementById("subCopyMd").onclick = async () => {
  const fd = new FormData(document.getElementById("subForm"));
  const err = validateSub(fd);
  if (err) { subErr.textContent = err; subErr.hidden = false; return; }
  subErr.hidden = true;
  const rawDesc = String(fd.get("desc") || "").trim();
  const desc = rawDesc && !/[.!?]$/.test(rawDesc) ? rawDesc + "." : rawDesc;
  const md = `- [${String(fd.get("title") || "").trim()}](${String(fd.get("url") || "").trim()}) — ${desc}`;
  try { await navigator.clipboard.writeText(md); toast("Copied Markdown entry"); } catch (_) {}
};
document.getElementById("subForm").onsubmit = e => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const err = validateSub(fd);
  if (err) { subErr.textContent = err; subErr.hidden = false; return; }
  const rawTitle = String(fd.get("title") || "").trim();
  const rawUrl = String(fd.get("url") || "").trim();
  const rawCat = String(fd.get("cat") || "").trim();
  const rawDesc = String(fd.get("desc") || "").trim();
  const desc = rawDesc && !/[.!?]$/.test(rawDesc) ? rawDesc + "." : rawDesc;
  const title = encodeURIComponent(`[Add] ${rawTitle}`);
  const body = encodeURIComponent(`### Title\n\n${rawTitle}\n\n### HTTPS URL\n\n${rawUrl}\n\n### Category\n\n${rawCat}\n\n### One-line Description\n\n${desc}\n\n### Duplicate Check\n\n- [x] I searched One Nomad and confirmed this URL is not already listed.`);
  window.open(`https://github.com/aamirmanisa/onenomad/issues/new?template=suggest-link.yml&labels=submission&title=${title}&body=${body}`, "_blank", "noopener,noreferrer");
  subM.close();
};

// Global keyboard shortcuts
document.addEventListener("keydown", e => {
  const tag = document.activeElement ? document.activeElement.tagName : "";
  const typing = ["INPUT", "TEXTAREA", "SELECT"].includes(tag);
  const detailOpen = document.getElementById("detailModal").open;
  const anyDialog = Boolean(document.querySelector("dialog[open]"));

  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
    e.preventDefault();
    openCmd();
  } else if (detailOpen && e.key === "ArrowLeft") {
    e.preventDefault();
    openDetail(curIdx - 1);
  } else if (detailOpen && e.key === "ArrowRight") {
    e.preventDefault();
    openDetail(curIdx + 1);
  } else if (!typing && !anyDialog && e.key === "/") {
    e.preventDefault();
    document.getElementById("heroQ").focus();
  } else if (!typing && !anyDialog && e.key.toLowerCase() === "r" && !e.metaKey && !e.ctrlKey && !e.altKey) {
    e.preventDefault();
    openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
  } else if (!typing && !anyDialog && e.key === "?") {
    e.preventDefault();
    const pop = document.getElementById("shortcutsPop");
    if (pop && typeof pop.togglePopover === "function") pop.togglePopover();
  }
});

// Hydrate IndexedDB bookmarks, then load data.json
idbReadSaved().then(idbList => {
  if (idbList && idbList.length) {
    let changed = false;
    idbList.forEach(u => { if (typeof u === "string" && !savedSet.has(u)) { savedSet.add(u); changed = true; } });
    if (changed) {
      document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
      if (viewTab === "saved" && allItems.length) apply();
    }
  }
});

fetch("data.json").then(r => r.json()).then(data => {
  topics = data.topics; allItems = data.items; diverseItems = roundRobin(allItems);
  const cats = new Set(allItems.map(x => x.c)).size;
  document.getElementById("heroSub").textContent = `${allItems.length.toLocaleString()} handpicked links across ${cats} categories.`;
  savePersist(); readURL(); renderTopics(); populateCats(); populateSubs(); renderCollections();
  setTab(viewTab, false);
}).catch(() => { document.getElementById("heroSub").textContent = "Failed to load directory data."; });

// Service Worker registration with update-available toast
if ("serviceWorker" in navigator) {
  window.addEventListener("load", () => {
    navigator.serviceWorker.register("sw.js").then((reg) => {
      const promptUpdate = (worker) => {
        if (!worker) return;
        toast("Update available", "Reload", () => {
          worker.postMessage({ type: "SKIP_WAITING" });
        });
      };
      if (reg.waiting) promptUpdate(reg.waiting);
      reg.addEventListener("updatefound", () => {
        const nw = reg.installing;
        if (!nw) return;
        nw.addEventListener("statechange", () => {
          if (nw.state === "installed" && navigator.serviceWorker.controller) {
            promptUpdate(nw);
          }
        });
      });
      let refreshing = false;
      navigator.serviceWorker.addEventListener("controllerchange", () => {
        if (!refreshing) { refreshing = true; location.reload(); }
      });
    }).catch(() => {});
  });
}
