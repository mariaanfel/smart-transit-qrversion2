// Single-page application logic: search, routes, booking and "my tickets" all live on index.html.
const $ = id => document.getElementById(id);
const from = $("from"), to = $("to"), sdate = $("sdate"), pax = $("pax"), results = $("results"), smsg = $("smsg");
const routeSel = $("route"), dateInput = $("date"), qty = $("qty"), msg = $("msg"), tmsg = $("tmsg");
const mytickets = $("mytickets"), refInput = $("ref");
let routes = [];

const t = new Date(); t.setMinutes(t.getMinutes() - t.getTimezoneOffset());
const TODAY = t.toISOString().slice(0, 10);
sdate.min = dateInput.min = TODAY; sdate.value = dateInput.value = TODAY;
pax.innerHTML = Array.from({ length: 10 }, (_, i) => `<option value="${i + 1}">${i + 1} passenger${i ? "s" : ""}</option>`).join("");

const goTo = id => $(id).scrollIntoView({ behavior: "smooth", block: "start" });

/* ---------- routes, search ---------- */
function fillTo() {                                    // only destinations that exist for the chosen origin
  const dests = [...new Set(routes.filter(r => r.origin === from.value).map(r => r.destination))].sort();
  to.innerHTML = dests.map(d => `<option>${esc(d)}</option>`).join("");
}

function routeCard(r) {
  return `<div class="route"><div class="path">${esc(r.origin)} ${ARROW_SVG} ${esc(r.destination)}</div>
    <div class="price">From <b>${money(r.price)}</b> / passenger</div>
    <button class="btn" type="button" data-route="${r.id}">Book this route</button></div>`;
}

async function loadRoutes() {
  try {
    routes = await api(BOOKING_API + "/routes");
    const origins = [...new Set(routes.map(r => r.origin))].sort();
    from.innerHTML = origins.map(o => `<option>${esc(o)}</option>`).join("");
    fillTo();
    routeSel.innerHTML = '<option value="">Select a route</option>' +
      routes.map(r => `<option value="${r.id}">${esc(r.origin)} \u2192 ${esc(r.destination)} (${money(r.price)})</option>`).join("");
    $("routelist").innerHTML = routes.length ? routes.map(routeCard).join("") : '<div class="empty">No routes available yet.</div>';
    const cities = new Set(routes.flatMap(r => [r.origin, r.destination]));
    $("h-routes").textContent = $("b-routes").textContent = routes.length;
    $("b-cities").textContent = cities.size;
    updateSummary();
  } catch (e) {
    showMsg(smsg, e.message, "error");
    $("routelist").innerHTML = '<div class="empty">Routes unavailable.</div>';
  }
}

from.addEventListener("change", fillTo);

$("search").addEventListener("submit", ev => {
  ev.preventDefault(); smsg.className = "msg";
  const r = routes.find(x => x.origin === from.value && x.destination === to.value);
  results.className = "results show";
  if (!r) { results.innerHTML = '<div class="empty">No bus found for this journey.</div>'; return; }
  const n = parseInt(pax.value);
  results.innerHTML = `<div class="route" style="flex-direction:row;align-items:center;justify-content:space-between;flex-wrap:wrap">
    <div><div class="path">${esc(r.origin)} ${ARROW_SVG} ${esc(r.destination)}</div>
    <div class="price">${fmtDay(sdate.value)} &middot; ${n} passenger${n > 1 ? "s" : ""} &middot; Total <b>${money(r.price * n)}</b></div></div>
    <button class="btn amber" type="button" data-route="${r.id}" data-date="${esc(sdate.value)}" data-qty="${n}">Book now</button></div>`;
});

/* "Book" buttons (search result and route cards): fill the booking section of THIS page and scroll to it */
document.addEventListener("click", ev => {
  const b = ev.target.closest("button[data-route]"); if (!b) return;
  routeSel.value = b.dataset.route;
  if (b.dataset.date) dateInput.value = b.dataset.date;
  if (b.dataset.qty) qty.value = b.dataset.qty;
  updateSummary(); goTo("book");
  setTimeout(() => $("name").focus({ preventScroll: true }), 500);
});

/* ---------- booking section ---------- */
function updateSummary() {
  const r = routes.find(x => String(x.id) === routeSel.value), n = parseInt(qty.value) || 0;
  $("s-route").textContent = r ? r.origin + " \u2192 " + r.destination : "-";
  $("s-date").textContent = dateInput.value ? fmtDay(dateInput.value) : "-";
  $("s-qty").textContent = n || "-";
  $("s-total").textContent = r && n ? money(r.price * n) : "-";
}
[routeSel, dateInput, qty].forEach(el => el.addEventListener("input", updateSummary));

$("form").addEventListener("submit", async ev => {
  ev.preventDefault();
  const name = $("name").value.trim(), q = parseInt(qty.value);
  if (!routeSel.value) return showMsg(msg, "Please select a route.", "error");
  if (name.length < 2) return showMsg(msg, "Please enter the passenger name.", "error");
  if (!(q >= 1 && q <= 10)) return showMsg(msg, "Number of tickets must be between 1 and 10.", "error");
  const btn = $("submit"); btn.disabled = true;
  try {
    const b = await postJSON(BOOKING_API + "/bookings", {
      passenger_name: name, email: $("email").value.trim() || null,
      route_id: parseInt(routeSel.value), travel_date: dateInput.value, quantity: q });
    rememberBooking(b.booking_ref);
    showMsg(msg, "Booking confirmed: " + b.booking_ref, "info");
    $("name").value = ""; $("email").value = "";
    renderBooking(b); loadStats();
    setTimeout(() => goTo("tickets"), 400);          // same page: jump to the "My tickets" section
  } catch (e) { showMsg(msg, e.message, "error"); }
  btn.disabled = false;
});

/* ---------- my tickets section ---------- */
function pass(b, tk, i) {
  return `<div class="pass"><div class="main">
    <div class="tag"><b>BOARDING TICKET ${i + 1} / ${b.quantity}</b><span class="badge ${esc(tk.status)}">${esc(tk.status)}</span></div>
    <div class="trip"><div class="city"><small>FROM</small><strong>${esc(b.route.origin)}</strong></div>${ARROW_SVG}
      <div class="city"><small>TO</small><strong>${esc(b.route.destination)}</strong></div></div>
    <div class="facts"><div><small>PASSENGER</small><b>${esc(b.passenger_name)}</b></div><div><small>DATE</small><b>${fmtDay(b.travel_date)}</b></div>
      <div><small>BOOKING ID</small><b>${esc(b.booking_ref)}</b></div><div><small>PRICE</small><b>${money(b.route.price)}</b></div></div>
  </div><div class="stub">
    <img alt="QR code ${esc(tk.ticket_id)}" src="${BOOKING_API}/tickets/${encodeURIComponent(tk.ticket_id)}/qr">
    <div class="tid">${esc(tk.ticket_id)}</div></div></div>`;
}

function renderBooking(b) {
  refInput.value = b.booking_ref;
  mytickets.innerHTML = b.tickets.map((tk, i) => pass(b, tk, i)).join("") +
    '<button class="btn ghost noprint" type="button" onclick="window.print()">Print tickets</button>';
}

async function showTickets(ref, silent) {
  tmsg.className = "msg";
  try {
    const b = await api(BOOKING_API + "/bookings/" + encodeURIComponent(ref));
    rememberBooking(b.booking_ref); renderBooking(b);
  } catch (e) { if (!silent) showMsg(tmsg, e.message, "error"); }
}

$("lookup").addEventListener("submit", ev => {
  ev.preventDefault(); const ref = refInput.value.trim(); if (ref) showTickets(ref, false);
});

/* ---------- stats band, navigation highlight ---------- */
async function loadStats() {
  try { $("b-tickets").textContent = (await api(BOOKING_API + "/tickets?limit=2000")).length; } catch (e) { /* ignore */ }
  try { $("b-valid").textContent = (await api(VALIDATION_API + "/stats")).valid; } catch (e) { /* ignore */ }
}

const SECTIONS = ["home", "routes", "book", "tickets"];
function highlightNav() {
  let current = "home";
  for (const id of SECTIONS) if ($(id).getBoundingClientRect().top <= 140) current = id;
  if (innerHeight + scrollY >= document.body.scrollHeight - 4) current = "help";
  document.querySelectorAll("nav.main a[data-nav]").forEach(a => a.classList.toggle("active", a.dataset.nav === current));
}
addEventListener("scroll", highlightNav, { passive: true }); highlightNav();

loadRoutes(); loadStats();
const last = lastBooking(); if (last) showTickets(last, true);
