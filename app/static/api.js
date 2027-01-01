/* TripDay API layer. Active only when this page is served by the TripDay backend (GET /health works).
   Local state in the page stays the UI model; every change is written through to the API and the
   server's version is re-read when the write queue is empty, so the server is the source of truth. */
const API = { dest: null, tripCities: [], cityOf: [], transfers: [], earliest: {}, on: false, token: null, me: null, ids: {}, byId: {}, list: [], trip: null, stop: {}, raw: {}, err: "", pending: 0, q: Promise.resolve() };
try { API.token = localStorage.getItem("td_tok"); } catch (e) {}
const ready = () => API.on && API.token && API.trip;

async function apiCall(path, o = {}) {
  const h = {};
  if (API.token) h.Authorization = "Bearer " + API.token;
  let body = o.form;
  if (o.json) { h["Content-Type"] = "application/json"; body = JSON.stringify(o.json); }
  const r = await fetch(path, { method: o.method || "GET", headers: h, body });
  if (r.status === 401 && API.token && !path.startsWith("/auth")) logout(true);
  if (!r.ok) {
    let m = "Request failed";
    try { const j = await r.json(); m = typeof j.detail === "string" ? j.detail : (j.detail && j.detail[0] && j.detail[0].msg) || m; } catch (e) {}
    throw new Error(m);
  }
  return r.status === 204 ? null : r.json();
}

function enqueue(fn, refresh) {
  API.pending++;
  API.q = API.q.then(fn).catch(e => toast("Not saved: " + e.message)).finally(async () => {
    API.pending--;
    API.recap = null; if (!API.pending && ["wrap", "recap"].includes(S.view)) fetchRecap();
    if (refresh && !API.pending && API.trip) { try { hydrate(await apiCall("/trips/" + API.trip), true); S.keep = 1; render(); } catch (e) {} }
  });
}

/* ---------- loading data into the page ---------- */
function hydrate(t, keep) {
  API.trip = t.id; API.shared = !!t.shared; S.date = t.start_date; S.days = t.days.length; API.stop = {};
  API.tripCities = t.cities.map(c => c.city); API.cityOf = t.days.map(d => d.city); API.transfers = t.transfers || [];
  API.earliest = {}; t.days.forEach(d => { if (d.earliest_min) API.earliest[d.day_index] = d.earliest_min; });
  if (!keep) { S.cities = API.tripCities.slice(); S.cd = {}; t.cities.forEach(c => { S.cd[c.city] = c.days; }); }
  S.plan = t.days.map(d => d.stops.map(s => { const p = ALL.find(x => x.n === s.place.name); API.stop[p.n] = s.stop_id; return p; }));
  const man = {}; t.days.forEach(d => { if (d.manual) man[d.day_index] = 1; }); S.man = man;
  if (!keep) { S.day = 0; S.opt = null; S.pt = "itin"; S.skip = null; S.rain = false; S.dp = {}; S.dn = {}; S.dia = {}; S.dpid = {}; API.raw = {}; }
  if (S.day >= S.plan.length) S.day = 0;
  if (!keep) loadBrief();
}
async function refreshPhotos() {
  const ph = await apiCall(`/trips/${API.trip}/photos`);
  S.dp = {}; S.dpid = {};
  Object.values(S.dia).forEach(x => { delete x.i; });
  ph.forEach(x => {
    if (x.place_id) { const n = API.byId[x.place_id]; (S.dia[n] = S.dia[n] || {}).i = x.url; }
    else if (x.day_index != null) { (S.dp[x.day_index] = S.dp[x.day_index] || []).push(x.url); (S.dpid[x.day_index] = S.dpid[x.day_index] || []).push(x.id); }
  });
}
async function loadTrips() { API.list = await apiCall("/trips"); }
async function openTrip(id) {
  try {
    hydrate(await apiCall("/trips/" + id));
    const lg = await apiCall(`/trips/${id}/logs`);
    lg.days.forEach(l => { S.dn[l.day_index] = { m: l.mood, t: esc(l.note) }; API.raw["d" + l.day_index] = l.note; });
    lg.places.forEach(l => { const n = API.byId[l.place_id]; S.dia[n] = Object.assign(S.dia[n] || {}, { m: l.mood, t: esc(l.note) }); API.raw["p" + n] = l.note; });
    await refreshPhotos();
    try { const f = await apiCall(`/trips/${id}/flashback`); if (f.status === "scheduled") S.fl = { on: 1, ch: f.channel === "email" ? "Email" : "Text message", to: f.destination, pv: 0 }; } catch (e) {}
    S.view = "plan"; S.tab = "plan"; render();
  } catch (e) { toast(e.message); }
}
async function delTrip(id) {
  if (!confirm("Delete this trip and its photos?")) return;
  try { await apiCall("/trips/" + id, { method: "DELETE" }); if (API.trip === id) { API.trip = null; S.plan = null; } await loadTrips(); S.keep = 1; render(); } catch (e) { toast(e.message); }
}

/* ---------- sign in ---------- */
const isGuest = () => !!(API.me && API.me.guest);
function openAuth(mode) { S.auth = mode; S.menu = 0; API.err = ""; S.view = "home"; S.tab = "plan"; S.keep = 0; render(); }
function authView() {
  const g = isGuest(), reg = S.auth === "register";
  const title = reg ? (g ? "Save your trips with a free account" : "Create your free account") : "Log in to TripDay";
  const sub = reg ? (g ? "Everything you planned as a guest stays: trips, notes and photos, on any device." : "Your trips, photos and notes are saved and open on any device.")
    : (g ? "Your guest trips on this device will be added to your account." : "Open your saved trips on this device.");
  return `<div class="hero"><h1>${title}</h1><p>${sub}</p></div>
<div class="card"><label>Email</label><input id="ae" type="email" autocomplete="email"><label>Password (8 or more characters)</label><input id="ap" type="password" autocomplete="${reg ? "new-password" : "current-password"}">
<button class="btn" onclick="authGo('${reg ? "register" : "login"}')">${reg ? "Create account" : "Log in"}</button>
<button class="btn alt" onclick="openAuth('${reg ? "login" : "register"}')">${reg ? "I already have an account" : "Create a free account"}</button>
<div class="mut" style="margin-top:8px" role="alert">${esc(API.err || "")}</div><div class="mut" style="margin-top:10px;font-size:13px">By creating an account you agree to how we handle your data in our <a href="/privacy" target="_blank" rel="noopener">privacy policy</a>.</div></div>
<button class="btn alt" onclick="S.auth=null;S.keep=0;render()">${g ? "Not now, keep planning" : "Continue without an account"}</button>`;
}
async function startGuest() {
  const r = await apiCall("/auth/guest", { method: "POST" });
  API.token = r.access_token; try { localStorage.setItem("td_tok", API.token); } catch (e) {}
  API.me = await apiCall("/me");
}
async function authGo(mode) {
  const email = $("#ae").value.trim(), password = $("#ap").value, wasGuest = isGuest(), guestTok = API.token;
  try {
    let r;
    if (mode === "register" && wasGuest) r = await apiCall("/auth/upgrade", { method: "POST", json: { email, password, home_country: S.hc } });
    else r = await apiCall("/auth/" + mode, { method: "POST", json: { email, password, home_country: S.hc } });
    API.token = r.access_token; try { localStorage.setItem("td_tok", API.token); } catch (e) {}
    let moved = 0;
    if (mode === "login" && wasGuest) { try { moved = (await apiCall("/auth/claim", { method: "POST", json: { guest_token: guestTok } })).moved; } catch (e) {} }
    API.err = ""; API.me = await apiCall("/me"); await loadTrips(); S.auth = null;
    toast(mode === "register" ? (wasGuest ? "Account created. Your trips are saved." : "Welcome to TripDay") : (moved ? `Logged in. ${moved} guest trip${moved > 1 ? "s" : ""} added to your account.` : "Logged in"));
    gaEvent(mode === "register" ? "sign_up" : "login", { from_guest: wasGuest });
  } catch (e) { API.err = e.message; }
  S.keep = 1; render();
}
function logout(silent) {
  S.auth = null; API.token = null; API.me = null; API.trip = null; API.list = []; S.plan = null; S.view = "home"; S.tab = "plan";
  try { localStorage.removeItem("td_tok"); } catch (e) {}
  if (!silent) render();
}
async function exportData() {
  try {
    const r = await fetch("/me/export", { headers: { Authorization: "Bearer " + API.token } });
    const a = document.createElement("a"); a.href = URL.createObjectURL(await r.blob()); a.download = "tripday-export.json"; a.click();
  } catch (e) { toast("Export failed"); }
}
async function deleteAcct() {
  if (!confirm("Delete your account and all trips and photos? This cannot be undone.")) return;
  try { await apiCall("/me", { method: "DELETE" }); logout(true); toast("Account deleted"); render(); } catch (e) { toast(e.message); }
}
const tripsCard = () => !API.list.length ? "" : `<div class="card"><b>Your saved trips</b>${API.list.map(t => `<div class="row" style="margin-top:10px"><span><b>${esc(t.city)}</b><br><span class="mut">${t.start_date} · ${t.days} day${t.days > 1 ? "s" : ""}</span></span><span><button class="btn sm" onclick="openTrip(${t.id})">Open</button> <button class="btn sm alt" onclick="delTrip(${t.id})">Delete</button></span></div>`).join("")}</div>`;
/* Shown when this page cannot reach the TripDay server (opened as a file or from another site): only the built-in Jaipur demo works then. */
const LIVE_APP = "https://tripday-yjw1.onrender.com/app/";
const offlineNote = () => `<div class="card" role="status" style="border:1px solid var(--warn)"><b>Demo copy: not connected</b><div class="mut" style="margin:4px 0 10px">This copy of TripDay is not connected to the server, so only the Jaipur demo works and nothing is saved. All states, cities and features are in the full app.</div><a class="btn" style="display:inline-block;text-decoration:none;text-align:center" href="${LIVE_APP}">Open the full app</a></div>`;
const guestNote = () => !API.token
  ? `<div class="card" style="display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap"><span><b>Plan your trip, no sign-up needed</b><br><span class="mut">Have an account? Log in to see your saved trips.</span></span><button class="btn sm alt" style="margin:0" onclick="openAuth('login')">Log in</button></div>`
  : isGuest() ? `<div class="card" style="display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap"><span><b>You're planning as a guest</b><br><span class="mut">Trips stay on this device for ${30} days. Create a free account to keep them for good.</span></span><span class="row" style="gap:8px"><button class="btn sm" style="margin:0" onclick="openAuth('register')">Create account</button><button class="btn sm alt" style="margin:0" onclick="openAuth('login')">Log in</button></span></div>` : "";
const home0 = home;
home = function () {
  if (!API.on) return (API.checked ? offlineNote() : "") + home0();
  if (S.auth) return authView();
  return `${guestNote()}${tripsCard()}${home0()}<p class="mut" style="text-align:center;margin:18px 0 6px">Need a hand? <a href="/help" target="_blank" rel="noopener">How to use TripDay</a></p>`;
};
/* Account and data controls live in the side menu (index.html drawer). */
menuExtra = function () {
  if (!API.on) return "";
  const signIn = `<div class="row" style="gap:8px;justify-content:flex-start;flex-wrap:wrap"><button class="btn sm" style="margin:0" onclick="openAuth('register')">Create account</button><button class="btn sm alt" style="margin:0" onclick="openAuth('login')">Log in</button></div>`;
  if (!API.token) return `<div class="card"><b>Account</b><div class="mut" style="margin:4px 0 10px">You can plan without an account. Sign in to keep trips on any device.</div>${signIn}</div>`;
  if (isGuest()) return `<div class="card"><b>Account</b><div class="mut" style="margin:4px 0 10px">Guest: trips are kept on this device for 30 days.</div>${signIn}</div>
<div class="card"><b>Your data</b><div class="row" style="margin-top:8px;gap:8px;flex-wrap:wrap"><button class="btn sm alt" onclick="exportData()">Export my data</button><button class="btn sm alt" onclick="S.menu=0;deleteAcct()">Delete guest data</button>${GA.id ? `<button class="btn sm alt" onclick="gaToggle()">Analytics cookies: ${GA.ok() ? "on" : "off"}</button>` : ""}</div></div>`;
  return `<div class="card"><b>Account</b><div class="mut" style="margin:4px 0 10px;overflow-wrap:anywhere">${esc(API.me ? API.me.email : "")}</div><button class="btn sm alt" onclick="S.menu=0;logout()">Log out</button></div>
<div class="card"><b>Your data</b><div class="row" style="margin-top:8px;gap:8px;flex-wrap:wrap"><button class="btn sm alt" onclick="exportData()">Export my data</button><button class="btn sm alt" onclick="S.menu=0;deleteAcct()">Delete account</button>${GA.id ? `<button class="btn sm alt" onclick="gaToggle()">Analytics cookies: ${GA.ok() ? "on" : "off"}</button>` : ""}</div></div>`;
};

/* ---------- write-through wrappers ---------- */
function wrapFn(n, pre, post) {
  const f = window[n];
  window[n] = function (...a) { const on = ready(), c = on && pre ? pre(a) : null, r = f.apply(this, a); if (on && post) post(a, c); return r; };
}
const planSnap = () => S.plan ? S.plan.map(d => d.slice()) : null;  /* not "snap": the page may define its own */
const sid = p => API.stop[p.n];
function syncAfter(before) {
  if (!before || !S.plan) return;
  S.plan.forEach((day, d) => {
    const b = before[d] || [];
    if (day.map(p => p.n).join("|") === b.map(p => p.n).join("|")) return;
    enqueue(async () => {
      for (const p of day.filter(x => !b.includes(x))) {
        const t = await apiCall(`/trips/${API.trip}/stops`, { method: "POST", json: { place_id: API.ids[p.n], day_index: d } });
        t.days.forEach(dy => dy.stops.forEach(s => { API.stop[s.place.name] = s.stop_id; }));
      }
      for (const p of b.filter(x => !day.includes(x))) { const id = sid(p); if (id) { await apiCall(`/trips/${API.trip}/stops/${id}`, { method: "DELETE" }); API.stop[p.n] = null; } }
      if (S.man[d] && day.every(sid)) await apiCall(`/trips/${API.trip}/reorder`, { method: "POST", json: { day_index: d, stop_ids: day.map(sid) } });
    }, true);
  });
}
["optRun", "optRevert", "mv", "skipStop", "lighter", "unskip", "swap", "addPlace", "addAny"].forEach(n => wrapFn(n, planSnap, (a, before) => syncAfter(before)));

const make0 = make;
make = function () {
  if (!(API.on && API.token)) return make0();
  if (S.cities.length > 1 || !S.cd) autoSplit();
  const body = { start_date: S.date, days: S.days, who: S.who, pace: S.pace, interests: S.int, avoid_steep: S.acc, diet: S.diet,
    cities: S.cities, city_days: S.cities.map(c => S.cd[c]) };
  S.plan = Array.from({ length: S.days }, () => []); S.man = {}; S.day = 0; S.opt = null; S.pt = "itin"; S.skip = null; S.rain = false; API.trip = null; S.loading = 1;
  apiCall("/trips", { method: "POST", json: body })
    .then(async t => { S.loading = 0; hydrate(t, false); await loadTrips(); S.keep = 1; render(); })
    .catch(e => { S.loading = 0; S.plan = null; S.view = "home"; toast("Trip not saved: " + e.message); S.keep = 1; render(); });
};
const makeSigned = make;
make = function () {
  if (!(API.on && !API.token)) return makeSigned();
  S.plan = Array.from({ length: S.days }, () => []); S.day = 0; S.loading = 1;
  startGuest().then(() => makeSigned())
    .catch(e => { S.loading = 0; S.plan = null; S.view = "home"; toast("Could not start planning: " + e.message); S.keep = 1; render(); });
};

wrapFn("dnset", a => { if (a[1] === "t") API.raw["d" + a[0]] = a[2]; }, a => {
  const d = a[0], x = S.dn[d] || {};
  enqueue(() => apiCall(`/trips/${API.trip}/days/${d}/log`, { method: "PUT", json: { mood: x.m || null, note: API.raw["d" + d] || "" } }));
});
 wrapFn("dset", a => { if (a[1] === "t") API.raw["p" + a[0]] = a[2]; }, a => {
  if (a[1] === "i") return;
  const n = a[0], x = S.dia[n] || {};
  enqueue(() => apiCall(`/trips/${API.trip}/places/${API.ids[n]}/log`, { method: "PUT", json: { mood: x.m || null, note: API.raw["p" + n] || "" } }));
});
 wrapFn("fbSet", a => { if (a[0] === "t") API.raw.fb = a[1]; });
 wrapFn("fbSend", null, () => {
  if (!S.fb.sent) return;
  enqueue(() => apiCall(`/trips/${API.trip}/feedback`, { method: "POST", json: { rating: S.fb.r || null, tags: S.fb.tags, text: API.raw.fb || "" } }));
});
 wrapFn("flSave", () => { const e = $("#flt"); return e ? e.value.trim() : ""; }, (a, to) => {
  if (!S.fl.on) return;
  const ch = S.fl.ch === "Email" ? "email" : "sms", tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Kolkata";
  enqueue(async () => {
    try { await apiCall(`/trips/${API.trip}/flashback`, { method: "POST", json: { channel: ch, destination: to, consent: true, timezone: tz } }); }
    catch (e) { S.fl = { on: 0, ch: S.fl.ch, to: "", pv: 0 }; S.keep = 1; render(); throw e; }
  });
});
function flCancel() {
  S.fl = { on: 0, ch: "Email", to: "", pv: 0 }; S.keep = 1; render();
  if (ready()) enqueue(() => apiCall(`/trips/${API.trip}/flashback`, { method: "DELETE" }));
}

/* photos: upload to the API, then re-read the server's list so ids and URLs are real */
function uploadFiles(fs, extra) {
  toast("Uploading " + fs.length + " photo" + (fs.length > 1 ? "s" : ""));
  enqueue(async () => {
    for (const f of fs) {
      const u = await new Promise(r => shrink(f, r, 1600)), b = await (await fetch(u)).blob(), fd = new FormData();
      fd.append("file", b, "photo.jpg"); Object.entries(extra).forEach(([k, v]) => fd.append(k, v));
      await apiCall(`/trips/${API.trip}/photos`, { method: "POST", form: fd });
    }
    await refreshPhotos(); S.keep = 1; render();
  });
}
const dayPics0 = dayPics, dpic0 = dpic;
dayPics = function (d, el) { if (!ready()) return dayPics0(d, el); const fs = [...el.files].slice(0, 6); el.value = ""; if (fs.length) uploadFiles(fs, { day_index: d }); };
dpic = function (n, el) { if (!ready()) return dpic0(n, el); const f = el.files[0]; el.value = ""; if (f) uploadFiles([f], { place_id: API.ids[n] }); };
 wrapFn("rmPic", a => (S.dpid[a[0]] || [])[a[1]], (a, id) => {
  S.dpid[a[0]].splice(a[1], 1);
  if (id) enqueue(() => apiCall("/photos/" + id, { method: "DELETE" }));
});

/* ---------- start ---------- */
(async function apiInit() {
  try { const r = await fetch("/health"); API.on = r.ok && (await r.json()).status === "ok"; } catch (e) { API.on = false; }
  API.checked = true;
  if (!API.on) { render(); return; }
  try { const d = await apiCall("/destinations"); API.dest = { states: d.states, counts: {}, food: d.food || {} }; Object.values(d.states).flat().forEach(c => { API.dest.counts[c.name] = c.places; }); } catch (e) {}
  S.state = "Rajasthan"; S.cities = ["Jaipur"]; S.cd = { Jaipur: S.days };
  /* /app/?city=Munnar (from a city guide page) preselects that destination */
  try {
    const want = new URLSearchParams(location.search).get("city");
    const st = want && API.dest && Object.keys(API.dest.states).find(s => API.dest.states[s].some(c => c.name === want));
    if (st) { S.state = st; S.cities = [want]; S.cd = { [want]: S.days }; }
  } catch (e) {}
  const cat = await apiCall("/places?full=true");
  cat.forEach(p => { API.ids[p.name] = p.id; API.byId[p.id] = p.name; });
  syncCatalog(cat);
  if (API.token) { try { API.me = await apiCall("/me"); await loadTrips(); } catch (e) {} }
  render();
})();

/* ================= remaining screens, read from the API ================= */
/* Catalogue: the server's place data (prices, hours, closed days, queues, tips, parking, etiquette) replaces the page's copy. */
function syncCatalog(list) {
  list.forEach(x => {
    let p = ALL.find(q => q.n === x.name);
    if (!p) { let h = 0; for (const ch of x.name) h = (h * 31 + ch.charCodeAt(0)) % 360; p = { n: x.name, hu: h, md: x.window === "sun" ? "Calm" : ({ Spiritual: "Peace", Views: "Awe", Food: "Delight", Shopping: "Buzz", History: "Wonder" })[x.tags[0]] || (x.window === "nt" ? "Lively" : "Curious") }; ALL.push(p); }
    p.city = x.city;
    Object.assign(p, { c: x.category, lat: x.lat, lng: x.lng, pop: x.popularity, m: x.visit_mins, pk: x.peak_hour, o: x.open_hour, x: x.close_hour,
      w: x.window, tg: x.tags, st: x.steep ? 1 : 0, in: x.indoor ? 1 : 0, c1: x.prices.indian, c2: x.prices.foreign,
      cd: x.closed_weekday == null ? -1 : (x.closed_weekday + 1) % 7,  /* server uses Mon=0, the page uses Sun=0 */
      q: x.queue_mins, em: x.emoji, fe: x.feel, tip: x.tip, pn: x.parking, et: x.etiquette || p.et,
      vf: x.verified ? x.verified.on : "", vsrc: x.verified ? x.verified.source : "", note: x.note || "", alert: x.alert || "", cm: x.closed_months || [] });
    p.local = x.hidden_gem ? 1 : 0; p.nw = x.new || undefined;
  });
}

/* Weather, season, best day and events for the trip dates */
async function loadBrief() {
  try { API.brief = (await apiCall(`/trips/${API.trip}/briefing`)).days; S.keep = 1; render(); } catch (e) {}
}
const evs0 = evs;
evs = i => API.brief && API.brief[i] ? API.brief[i].events.map(e => ({ n: e.name, t: e.text })) : evs0(i);
const wxCard0 = wxCard;
wxCard = function () {
  if (!API.brief || !API.brief[0]) return wxCard0();
  const b = API.brief[0], m = new Date(b.date + "T00:00:00").getMonth(), q = x => x >= 4 ? "g" : x == 3 ? "y" : "r";
  const cls = b.season === "in season" ? "g" : b.season === "shoulder season" ? "y" : "r";
  const note = b.weekday === "Saturday" || b.weekday === "Sunday" ? "Your first day is a weekend, so expect queues at the main sights."
    : b.quiet_weekday ? `Your first day is a ${b.weekday}, one of the quietest days.` : `Your first day is a ${b.weekday}, a fair choice.`;
  return `<div class="card"><div class="row"><b>${MN[m]} weather${API.tripCities.length > 1 ? " in " + esc(b.city) : ""}</b><span class="badge ${cls}">${b.season[0].toUpperCase() + b.season.slice(1)}</span></div><div class="mut">${tmp(b.low_c)} to ${tmp(b.high_c)}. ${b.note}</div><div class="tip">${b.tip}</div><div class="strip">${b.strip.map((x, i) => `<i class="${q(x)}${i == m ? " me" : ""}">${MN[i][0]}</i>`).join("")}</div><div class="mut">Best months for ${esc(b.city)}: ${b.best_months}. Best days are Tuesday to Thursday, when domestic crowds are lower. ${note}</div></div>`;
};
climFor = i => {
  const b = API.brief && API.brief[i]; if (!b) return CL[dd(i).getMonth()];
  return { h: b.high_c, l: b.low_c, k: b.kind, s: b.strip[new Date(b.date + "T00:00:00").getMonth()], n: b.note };
};

/* Budget (optional): costs come from the server */
const costKey = () => [API.trip, S.vis, S.mode, S.bud, S.plan.map(d => d.map(p => p.n).join(",")).join("|"), JSON.stringify(S.man)].join("#");
const budCard0 = budCard;
budCard = function (d) {
  if (!ready()) return budCard0(d);
  const k = costKey();
  if (API.costKey !== k) {
    if (API.costFetch !== k && !API.pending) {
      API.costFetch = k;
      apiCall(`/trips/${API.trip}/costs?visitor=${S.vis === "Foreign" ? "foreign" : "indian"}&mode=${S.mode.toLowerCase()}&budget=${S.bud}`)
        .then(c => { API.costs = c; API.costKey = k; S.keep = 1; render(); }).catch(() => {});
    }
    return budCard0(d);
  }
  const c = API.costs.days[S.day]; if (!c) return budCard0(d);
  return `<div class="card"><div class="row"><b>Day cost (sample prices)</b><span class="badge ${c.over_budget ? "r" : "g"}">${c.over_budget ? "Over budget" : "Within budget"}</span></div><div class="mut">Tickets ${mny(c.tickets)} · Getting around ${mny(c.travel)} · Food ${mny(c.food)}</div><div class="row" style="margin-top:6px"><b>${mny(c.total)} of ${mny(S.bud)}</b>${c.over_budget ? '<button class="btn sm" onclick="swap()">Swap costliest stop</button>' : ""}</div></div>`;
};
const budTab0 = budTab;
budTab = function () {
  if (!ready()) return budTab0();
  const card = budCard(sched(S.plan[S.day]));
  const total = API.costKey === costKey() ? API.costs.trip_total : S.plan.map((d, i) => { const s = S.day; S.day = i; const x = dayCost(sched(d)).tot; S.day = s; return x; }).reduce((a, b) => a + b, 0);
  return `${chips()}${card}<div class="card"><b>Trip total (sample prices)</b><div class="row" style="margin-top:6px"><span class="mut">${S.days} days</span><b>${mny(total)}</b></div></div>`;
};

/* Explore: places not yet in the trip */
const exKey = () => API.trip + "|" + S.plan.flat().map(p => p.n).sort().join();
function exList(used) {
  const local = ALL.filter(p => !used.includes(p) && (!API.tripCities.length || API.tripCities.includes(p.city)));
  if (!ready()) return local;
  const k = exKey();
  if (API.exKey === k) return API.ex.map(n => ALL.find(p => p.n === n)).filter(Boolean);
  if (API.exFetch !== k && !API.pending) {
    API.exFetch = k;
    apiCall(`/trips/${API.trip}/explore`).then(l => { API.ex = l.map(x => x.name); API.exKey = k; S.keep = 1; render(); }).catch(() => {});
  }
  return local;
}

/* Recap and day-end suggestions */
function fetchRecap() {
  if (!ready() || API.recapBusy) return;
  API.recapBusy = 1;
  apiCall(`/trips/${API.trip}/recap`).then(r => { API.recap = r; }).catch(() => { API.recap = { days: [] }; })
    .finally(() => { API.recapBusy = 0; S.keep = 1; if (["wrap", "recap"].includes(S.view)) render(); });
}
const sugg0 = sugg;
sugg = function (d) {
  if (!ready()) return sugg0(d);
  if (!API.recap) { if (!API.pending) fetchRecap(); return sugg0(d); }
  const x = API.recap.days[d]; return x ? x.suggestions : sugg0(d);
};

/* Safety: numbers, nearest help, scam alerts and visitor essentials */
const safe0 = safe;
safe = function () {
  if (!API.on) return safe0();
  const r = S.loc || (S.plan && S.plan.flat()[0]), key = S.hc + "|" + (r ? r.lat.toFixed(3) + "," + r.lng.toFixed(3) : "");
  if (API.safeKey !== key) {
    if (API.safeFetch !== key) {
      API.safeFetch = key;
      apiCall(`/safety?home_country=${encodeURIComponent(S.hc)}` + (r ? `&lat=${r.lat}&lng=${r.lng}` : ""))
        .then(s => { API.safe = s; API.safeKey = key; S.keep = 1; render(); }).catch(() => {});
    }
    return safe0();
  }
  const s = API.safe, n = s.nearest, e = s.embassy;
  const visitor = S.hc === "India" ? "" : `<div class="card"><b>Visitor essentials (${esc(S.hc)})</b><div class="mut" style="margin-top:6px">${e ? `Embassy: ${esc(e.name)}. Some countries also have consulates in Mumbai, so check your government site.<br>Travel advice: ${esc(e.advice_site)}<br>` : "Contact your embassy or high commission in New Delhi.<br>"}Register your trip with your government traveller programme if it has one, and keep digital and paper copies of your passport.</div>${ul(s.visitor_essentials)}<div class="mut">Sample information. Check your embassy website for current details.</div></div>`;
  return `<h2>Safety</h2><p class="mut">Sample data. Tap a number to call.</p><div class="card"><b>Emergency numbers</b>${s.emergency.map(x => `<div class="row" style="margin-top:6px"><span>${x.service}</span><a href="tel:${x.number}" style="color:var(--acc);font-weight:700">${x.number}</a></div>`).join("")}</div>${n ? `<div class="card"><b>Nearest help</b><div class="mut" style="margin-top:6px">Hospital: ${n.hospital.name}, ${dist(n.hospital.km)}<br>Police: ${n.police.name}, ${dist(n.police.km)}</div></div>` : ""}<button class="btn" onclick="shareLoc()">Share my live location</button><div class="card"><b>Women safety</b>${ul(s.women)}</div>${visitor}<div class="card"><b>Scam alerts</b>${ul(s.scams)}</div>`;
};

/* Tips: community tips with voting, reporting and posting */
async function loadTips() {
  if (API.tipsBusy) return; API.tipsBusy = 1;
  try { API.tips = Object.fromEntries(await Promise.all(Object.entries(API.ids).filter(([n]) => inTrip(ALL.find(p => p.n === n))).map(([n, id]) => apiCall(`/places/${id}/tips`).then(t => [n, t])))); }
  catch (e) { API.tips = API.tips || {}; }
  API.tipsBusy = 0; S.keep = 1; if (S.view === "tips") render();
}
const tips0 = tips;
tips = function () {
  if (!(API.on && API.token)) return tips0();
  if (!API.tips) { loadTips(); return `<h2>Spots locals recommend</h2><p class="mut">Loading tips</p>`; }
  return `<h2>Spots locals recommend</h2><p class="mut">Tips from locals and other travellers. Vote for helpful ones and report anything wrong or out of date.</p>` + ALL.filter(inTrip).map(p => {
    const id = API.ids[p.n];
    return `<div class="card"><div class="row"><h3>${p.em} ${p.n}</h3><span>${p.nw ? '<span class="badge g">New spot</span> ' : ""}${p.local ? '<span class="badge y">Hidden gem</span>' : ""}</span></div><div class="tip">${p.tip}</div><div class="mut">${p.local ? "Verified local" : "Traveller tip"} · Best around ${hr(bestHr(p))}</div>${(API.tips[p.n] || []).map(t => `<div class="tip"><div>${esc(t.note)}</div><div class="row mut"><span>Shared ${t.created}</span><span><button class="vote" onclick="tipVote(${t.id})">▲ ${t.votes}</button> <button class="vote" onclick="tipReport(${t.id})">Report</button></span></div></div>`).join("")}<div class="row" style="gap:6px;margin-top:8px"><input id="tn${id}" placeholder="Share your tip" maxlength="500"><button class="btn sm" onclick="tipAdd(${id})">Post</button></div></div>`;
  }).join("");
};
async function tipAdd(pid) {
  const note = $("#tn" + pid).value.trim();
  if (note.length < 5) { toast("Write at least 5 characters"); return; }
  try { await apiCall(`/places/${pid}/tips`, { method: "POST", json: { note } }); toast("Tip posted"); API.tips = null; loadTips(); } catch (e) { toast(e.message); }
}
async function tipVote(id) { try { await apiCall(`/tips/${id}/vote`, { method: "POST" }); API.tips = null; loadTips(); } catch (e) { toast(e.message); } }
async function tipReport(id) { try { await apiCall(`/tips/${id}/report`, { method: "POST" }); toast("Thanks. A moderator will review this tip."); API.tips = null; loadTips(); } catch (e) { toast(e.message); } }

const inTrip = p => !!p && (!API.tripCities.length || API.tripCities.includes(p.city));

/* ================= several cities in one trip ================= */
function splitDays(total, w) {
  const n = w.length, t = Math.max(total, n), rest = t - n, sum = w.reduce((a, b) => a + b, 0) || n, extra = w.map(x => Math.floor(rest * x / sum));
  let left = rest - extra.reduce((a, b) => a + b, 0);
  w.map((x, i) => [rest * x / sum - extra[i], i]).sort((a, b) => b[0] - a[0]).slice(0, left).forEach(([, i]) => { extra[i]++; });
  return extra.map(e => 1 + e);
}
function autoSplit() {
  if (S.cities.length < 2) { S.cd = { [S.cities[0]]: S.days }; return; }
  S.days = Math.max(S.days, S.cities.length);
  const ds = splitDays(S.days, S.cities.map(c => (API.dest && API.dest.counts[c]) || 5)); S.cd = {}; S.cities.forEach((c, i) => { S.cd[c] = ds[i]; });
}
setTotal = function (n) { S.days = Math.max(S.cities.length, Math.min(365, Math.floor(+n) || 1)); autoSplit(); S.keep = 1; render(); };
function pickState(st) { S.state = st; S.cities = [API.dest.states[st][0].name]; autoSplit(); S.keep = 1; render(); }
function toggleCity(c) {
  if (S.cities.includes(c)) { if (S.cities.length > 1) S.cities = S.cities.filter(x => x !== c); }
  else if (S.cities.length < 5) S.cities = S.cities.concat(c);
  autoSplit(); S.keep = 1; render();
}
function allCities() { S.cities = API.dest.states[S.state].map(c => c.name).slice(0, 5); autoSplit(); bestOrder(); }
function moveCity(i, d) { const j = i + d; if (j < 0 || j >= S.cities.length) return; [S.cities[i], S.cities[j]] = [S.cities[j], S.cities[i]]; S.keep = 1; render(); }
function cityDay(c, d) { S.cd[c] = Math.max(1, (S.cd[c] || 1) + d); S.days = S.cities.reduce((a, x) => a + S.cd[x], 0); S.keep = 1; render(); }
async function bestOrder() {
  if (S.cities.length < 2) { S.keep = 1; render(); return; }
  try {
    const r = await apiCall("/destinations/route?cities=" + encodeURIComponent(S.cities.join(","))); S.cities = r.order;
    toast("Best order: " + dist(r.total_km, 0) + " of road travel (sample distances)");
  } catch (e) { toast(e.message); }
  S.keep = 1; render();
}
destUI = function () {
  if (!API.dest) return `<label>State</label><select><option>Rajasthan</option></select><label>City (optional)</label><select><option>Jaipur</option></select>`;
  const states = Object.keys(API.dest.states), cs = API.dest.states[S.state] || [];
  return `<label>State</label><select onchange="pickState(this.value)">${states.map(x => `<option ${S.state === x ? "selected" : ""}>${x}</option>`).join("")}</select>
<label>Cities (choose one or more)</label><div class="tabs" style="flex-wrap:wrap">${cs.map(c => `<button class="${S.cities.includes(c.name) ? "on" : ""}" onclick="toggleCity('${c.name}')">${c.name}</button>`).join("")}${cs.length > 1 ? '<button onclick="allCities()">Whole state</button>' : ""}</div>
${S.cities.length > 1 ? `<div class="card" style="margin:8px 0"><b>Days in each city</b>${S.cities.map((c, i) => `<div class="row" style="margin-top:8px"><span><button class="vote" aria-label="Move up" onclick="moveCity(${i},-1)">▲</button> ${i + 1}. ${c}</span><span class="row" style="gap:6px"><button class="vote" aria-label="Fewer days in ${c}" onclick="cityDay('${c}',-1)">−</button><b>${S.cd[c]}</b><button class="vote" aria-label="More days in ${c}" onclick="cityDay('${c}',1)">+</button></span></div>`).join("")}<div class="mut" style="margin-top:8px">Total ${S.days} days. Travel between cities is added on the first day of each new city.</div><button class="btn sm alt" style="margin-top:8px" onclick="bestOrder()">Suggest best order</button></div>` : ""}`;
};
tripTitle = () => {
  const c = API.tripCities; if (!c || !c.length) return "Jaipur";
  return c.length === 1 ? c[0] : c.slice(0, -1).join(", ") + " and " + c[c.length - 1];
};
cityTag = (i) => API.tripCities.length > 1 && API.cityOf[i] ? `<br><span class="mut">${esc(API.cityOf[i])}</span>` : "";
cityBanner = function () {
  const c = API.cityOf[S.day]; if (!c || API.tripCities.length < 2) return "";
  const t = API.transfers.find(x => x.day_index === S.day);
  return `<div class="card"><b>${esc(c)}</b>${t ? `<div class="mut" style="margin-top:6px">Travel day: ${esc(t.from)} to ${esc(t.to)}, about ${dist(t.km, 0)} and ${t.hours} hours (${esc(t.options.toLowerCase())}). Your first stop starts after you arrive and settle in. Sample times.</div>` : ""}</div>`;
};
const freeDay0 = freeDay;
freeDay = function () { return S.loading ? '<div class="card"><b>Planning your trip</b><div class="mut">Choosing places and travel times.</div></div>' : freeDayAny(); };
/* The page's free-day card lists day trips from Jaipur, so other cities get their own card. */
function freeDayAny() {
  const c = API.cityOf[S.day]; if (!c || c === "Jaipur") return cityBanner() + freeDay0();
  const travel = API.transfers.some(x => x.day_index === S.day);
  return `${chips()}${cityBanner()}<div class="card"><h3>${travel ? "Travel day" : "Free day"}</h3><p class="mut" style="margin:6px 0">${travel ? "The journey takes most of " : "Nothing is planned for "}${WD[dd(S.day).getDay()]} ${fd(S.day)}. Rest, wander on your own, or add a place from Explore.</p></div>${evCard(S.day)}<button class="btn" onclick="S.view='add';render()">+ Add a place</button><button class="btn alt" onclick="S.view='wrap';render()">Finish Day ${S.day + 1}</button>`;
}

/* ================= lunch, dinner and where to stay, for every city ================= */
/* The page's own restaurant and neighbourhood lists cover Jaipur only. Elsewhere, suggest the regional food and a central base. */
const stateOf = c => Object.keys(API.dest.states).find(s => API.dest.states[s].some(x => x.name === c));
const foodCard0 = foodCard, stayCard0 = stayCard;
foodCard = function (l, p) {
  if (!API.dest || FD.some(f => km(p, f) < 40)) return foodCard0(l, p);
  const dish = API.dest.food[stateOf(p.city)]; if (!dish) return "";
  const diet = S.diet === "Any" ? "" : ` Ask for ${S.diet === "Halal" ? "halal" : S.diet.toLowerCase()} options.`;
  return `<div class="card" style="border-style:dashed"><span class="badge g">${l}</span><h3 style="margin-top:6px">Eat local near ${esc(p.n)}</h3><div class="mut">Look for ${esc(dish)}. Choose a busy, clean place.${diet}</div></div>`;
};
stayCard = function () {
  const a = S.plan ? S.plan.flat() : [];
  if (!API.dest || !a.length || a.every(p => ST.some(s => km(p, s) < 40))) return stayCard0();
  const rows = [...new Set(a.map(p => p.city))].map(c => {
    const ps = a.filter(p => p.city === c), mid = { lat: ps.reduce((s, p) => s + p.lat, 0) / ps.length, lng: ps.reduce((s, p) => s + p.lng, 0) / ps.length };
    const base = ps.slice().sort((x, y) => km(mid, x) - km(mid, y))[0];
    return `<div class="mut">${esc(c)}: stay near ${esc(base.n)}, the most central of your stops.</div>`;
  });
  return `<div class="card"><b>Where to stay</b>${rows.join("")}</div>`;
};

/* ================= Google Analytics (only with consent) ================= */
/* The Measurement ID comes from the server's GA_MEASUREMENT_ID setting via GET /config. Nothing from Google loads
   until the visitor accepts. The choice is kept in this browser and can be changed under "Your data". */
const GA = { id: null, on: false, last: "", ok() { try { return localStorage.getItem("td_ga") === "yes"; } catch (e) { return false; } } };
function gaStart() {
  if (GA.on || !GA.id) return; GA.on = true;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { dataLayer.push(arguments); };
  gtag("js", new Date()); gtag("config", GA.id);
  const s = document.createElement("script"); s.async = true; s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(GA.id); document.head.appendChild(s);
  GA.last = S.view + "/" + S.tab;
}
function gaEvent(name, params) { if (GA.on) gtag("event", name, params || {}); }
function gaChoice(yes) {
  try { localStorage.setItem("td_ga", yes ? "yes" : "no"); } catch (e) {}
  const b = document.getElementById("td-consent"); if (b) b.remove();
  if (yes) gaStart();
}
function gaToggle() {
  if (GA.ok()) {  // withdraw: forget the choice's cookies and reload without Analytics
    gaChoice(false);
    document.cookie.split(";").map(c => c.split("=")[0].trim()).filter(n => n.startsWith("_ga"))
      .forEach(n => { document.cookie = n + "=; Max-Age=0; path=/"; document.cookie = n + "=; Max-Age=0; path=/; domain=." + location.hostname; });
    location.reload();
  } else { gaChoice(true); S.keep = 1; render(); }
}
function gaBanner() {
  if (document.getElementById("td-consent")) return;
  const d = document.createElement("div"); d.id = "td-consent"; d.setAttribute("role", "dialog"); d.setAttribute("aria-label", "Analytics cookies");
  d.style.cssText = "position:fixed;left:50%;transform:translateX(-50%);bottom:calc(76px + env(safe-area-inset-bottom,0px));width:calc(100% - 32px);max-width:398px;z-index:6;background:var(--card);color:var(--ink);border:1px solid var(--line);border-radius:16px;padding:14px 16px;box-shadow:0 6px 24px rgba(0,0,0,.18);font-size:14px";
  d.innerHTML = `<b>Help us improve TripDay?</b><div class="mut" style="margin:4px 0 10px">We would like to use Google Analytics cookies to count visits and see which screens people use. Your trips, notes and photos are never shared. You can change this later in the ☰ menu under Your data. <a href="/privacy" target="_blank" rel="noopener">Privacy policy</a></div><div class="row" style="gap:8px"><button class="btn sm" style="flex:1;margin:0" onclick="gaChoice(true)">Allow</button><button class="btn sm alt" style="flex:1;margin:0" onclick="gaChoice(false)">No thanks</button></div>`;
  document.body.appendChild(d);
}
(function wrapForAnalytics() {
  const render0 = render;
  render = function (...a) {
    const r = render0.apply(this, a), k = S.view + "/" + S.tab;
    if (GA.on && k !== GA.last) { GA.last = k; gtag("event", "page_view", { page_title: "TripDay " + k, page_location: location.origin + location.pathname + "#" + k }); }
    return r;
  };
  const make1 = make;
  make = function (...a) { gaEvent("plan_trip", { cities: (S.cities || []).length, days: S.days }); return make1.apply(this, a); };
})();
(async function gaInit() {
  try { const c = await (await fetch("/config")).json(); GA.id = c.ga_id; } catch (e) { return; }
  if (!GA.id) return;
  let choice = null; try { choice = localStorage.getItem("td_ga"); } catch (e) {}
  if (choice === "yes") gaStart(); else if (choice !== "no") gaBanner();
})();

/* ================= Share a plan (WhatsApp or any app) ================= */
/* Creates a read-only link to the itinerary only: no notes, photos or email. The owner can stop sharing at any time. */
const planBody0 = planBody;
planBody = function (...a) {
  const h = planBody0.apply(this, a);
  if (!ready()) return h;
  return h + `<div class="card"><b>Share this plan</b><div class="mut" style="margin:4px 0 10px">Friends get a read-only link to the itinerary. Your notes and photos stay private.</div>
<div class="row" style="gap:8px;flex-wrap:wrap;justify-content:flex-start"><button class="btn sm" style="margin:0;background:#25d366" onclick="sharePlan('wa')">Share on WhatsApp</button><button class="btn sm alt" style="margin:0" onclick="sharePlan('any')">${navigator.share ? "More ways to share" : "Copy link"}</button>${API.shared ? '<button class="btn sm alt" style="margin:0" onclick="stopSharing()">Stop sharing</button>' : ""}</div></div>`;
};
async function sharePlan(how) {
  const wa = how === "wa" ? window.open("", "_blank") : null;  // open now, so the browser does not block it as a pop-up
  try {
    const { url } = await apiCall(`/trips/${API.trip}/share`, { method: "POST" });
    API.shared = true;
    const text = `My ${tripTitle()} trip plan (${S.days} day${S.days > 1 ? "s" : ""}) on TripDay: ${url}`;
    gaEvent("share", { method: how === "wa" ? "whatsapp" : "other" });
    if (wa) wa.location.href = "https://wa.me/?text=" + encodeURIComponent(text);
    else if (navigator.share) await navigator.share({ title: "TripDay plan", text: `My ${tripTitle()} trip plan on TripDay`, url }).catch(() => {});
    else { await navigator.clipboard.writeText(url); toast("Link copied"); }
  } catch (e) { if (wa) wa.close(); toast("Could not share: " + e.message); }
  S.keep = 1; render();
}
async function stopSharing() {
  try { await apiCall(`/trips/${API.trip}/share`, { method: "DELETE" }); API.shared = false; toast("Sharing stopped. The old link no longer works."); } catch (e) { toast(e.message); }
  S.keep = 1; render();
}
