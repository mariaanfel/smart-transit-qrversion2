const table = document.getElementById("table"), statsEl = document.getElementById("stats"), msg = document.getElementById("msg");
let tab = "tickets";

const badge = v => `<span class="badge ${esc(v)}">${esc(v)}</span>`;
const VIEWS = {
  tickets: { url: () => BOOKING_API + "/tickets", cols: ["Ticket", "Booking", "Passenger", "Route", "Travel date", "Status", "Used at"],
    row: t => [esc(t.ticket_id), esc(t.booking_ref), esc(t.passenger_name), esc(t.route), fmtDay(t.travel_date), badge(t.status), fmtDate(t.used_at)] },
  bookings: { url: () => BOOKING_API + "/bookings", cols: ["Reference", "Passenger", "Email", "Route", "Travel date", "Tickets", "Booked at"],
    row: b => [esc(b.booking_ref), esc(b.passenger_name), esc(b.email || "-"), esc(b.route.origin + " \u2192 " + b.route.destination), fmtDay(b.travel_date), b.quantity, fmtDate(b.created_at)] },
  validations: { url: () => VALIDATION_API + "/validations", cols: ["Time", "Ticket", "Result", "Reason"],
    row: v => [fmtDate(v.validated_at), esc(v.ticket_id), badge(v.result), esc(v.reason)] }
};

async function load() {
  msg.className = "msg";
  try {
    const v = VIEWS[tab], rows = await api(v.url());
    table.innerHTML = rows.length
      ? "<table><tr>" + v.cols.map(c => "<th>" + c + "</th>").join("") + "</tr>" +
        rows.map(r => "<tr>" + v.row(r).map(c => "<td>" + c + "</td>").join("") + "</tr>").join("") + "</table>"
      : '<div class="empty">No data yet.</div>';
  } catch (e) { showMsg(msg, e.message, "error"); }
  try {
    const s = await api(VALIDATION_API + "/stats");
    statsEl.innerHTML = [["Validations", s.total], ["Accepted (VALID)", s.valid], ["Rejected (INVALID)", s.invalid]]
      .map(([l, n]) => `<div class="stat"><b>${n}</b><span>${l}</span></div>`).join("");
  } catch (e) { /* statistics are optional */ }
}

document.querySelectorAll(".tabs [data-tab]").forEach(b => b.addEventListener("click", () => {
  tab = b.dataset.tab; document.querySelectorAll(".tabs [data-tab]").forEach(x => x.classList.toggle("active", x === b)); load();
}));
document.getElementById("refresh").addEventListener("click", load);
load(); setInterval(load, 10000);          // auto-refresh every 10 seconds
