// Small helper around fetch(): returns JSON or throws an Error with a readable message.
async function api(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch (e) {
    throw new Error("Cannot reach the server. Is the application running?");
  }
  let data = null;
  try { data = await response.json(); } catch (e) { /* no JSON body */ }
  if (!response.ok) {
    let detail = data && data.detail;
    if (Array.isArray(detail)) detail = detail.map(d => d.msg).join(", ");   // FastAPI validation errors
    throw new Error(detail || "Request failed (" + response.status + ")");
  }
  return data;
}
const postJSON = (url, body) => api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

function esc(value) {                      // prevents HTML injection when showing user-provided text
  return String(value ?? "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function fmtDate(iso) { return iso ? new Date(iso).toLocaleString() : "-"; }
function showMsg(el, text, kind) { el.textContent = text; el.className = "msg show " + kind; }

// ---- helpers shared by several pages ----
const ARROW_SVG = '<svg class="arrow" width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14M13 6l6 6-6 6"/></svg>';
const fmtDay = d => d ? new Date(d + "T00:00:00").toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" }) : "-";
const money = n => n + " DZD";

function rememberBooking(ref) { try { localStorage.setItem("lastBooking", ref); } catch (e) { /* storage may be blocked */ } }
function lastBooking() { try { return localStorage.getItem("lastBooking"); } catch (e) { return null; } }
