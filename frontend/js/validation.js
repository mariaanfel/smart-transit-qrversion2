const form = document.getElementById("form"), input = document.getElementById("tid"), msg = document.getElementById("msg");
const box = document.getElementById("result"), verdict = document.getElementById("verdict"), detail = document.getElementById("detail");
const icon = document.getElementById("icon"), recent = document.getElementById("recent"), history = [];
const cam = document.getElementById("cam"), video = document.getElementById("video");

const REASONS = {
  OK: "Ticket accepted. Passenger can board.",
  NOT_FOUND: "This ticket does not exist.",
  ALREADY_USED: "This ticket has already been used.",
  EXPIRED: "This ticket is no longer valid for the journey.",
  NOT_YET_VALID: "This ticket is not valid yet (journey date not reached).",
  BOOKING_INVALID: "The booking of this ticket is not valid.",
  TICKET_INVALID: "This ticket is not valid."
};

async function validate(id) {
  msg.className = "msg";
  const btn = document.getElementById("submit"); btn.disabled = true;
  try {
    const r = await postJSON(VALIDATION_API + "/validate", { ticket_id: id });
    box.className = "result show " + r.result;
    icon.textContent = r.result === "VALID" ? "\u2714" : "\u2716";
    verdict.textContent = r.result;
    detail.innerHTML = esc(REASONS[r.reason] || r.reason) + (r.passenger_name ? "<br><b>" + esc(r.passenger_name) + "</b> &middot; " + fmtDay(r.travel_date) : "");
    history.unshift(r);
    recent.className = "tablewrap";
    recent.innerHTML = "<table><tr><th>Time</th><th>Ticket</th><th>Result</th></tr>" +
      history.slice(0, 8).map(h => `<tr><td>${new Date(h.validated_at).toLocaleTimeString()}</td><td>${esc(h.ticket_id)}</td>
      <td><span class="badge ${h.result}">${h.result}</span></td></tr>`).join("") + "</table>";
  } catch (e) { box.className = "result"; showMsg(msg, e.message, "error"); }
  btn.disabled = false; input.value = ""; input.focus();      // ready for the next scan
}

form.addEventListener("submit", ev => {
  ev.preventDefault();
  const id = input.value.trim();
  if (!id) return showMsg(msg, "Enter or scan a ticket ID.", "error");
  validate(id);
});

// ---- optional camera scanning (needs a browser with BarcodeDetector, e.g. Chrome; HTTPS or localhost) ----
let stream = null, timer = null;
function stopCamera() {
  clearInterval(timer); timer = null;
  if (stream) stream.getTracks().forEach(t => t.stop());
  stream = null; video.classList.remove("on"); cam.textContent = "Use camera";
}
if ("BarcodeDetector" in window) {
  cam.style.display = "inline-flex";
  cam.addEventListener("click", async () => {
    if (stream) return stopCamera();
    try {
      const detector = new BarcodeDetector({ formats: ["qr_code"] });
      stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      video.srcObject = stream; await video.play(); video.classList.add("on"); cam.textContent = "Stop camera";
      timer = setInterval(async () => {
        try {
          const codes = await detector.detect(video);
          if (codes.length) { const id = codes[0].rawValue; stopCamera(); input.value = id; validate(id); }
        } catch (e) { /* frame not ready */ }
      }, 400);
    } catch (e) { stopCamera(); showMsg(msg, "Camera not available: type the ticket ID instead.", "error"); }
  });
}
