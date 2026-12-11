// Base URLs of the two services as seen by the browser.
// Normal case (Docker Compose / Kubernetes): the page is served by nginx, which proxies /api/booking and /api/validation.
// Development case: page opened as a file or with a dev server (Live Server 5500, http.server 8000...)
// -> call the services directly on ports 8001 and 8002 (CORS is enabled in both services).
const DEV_PORTS = ["5500", "5501", "3000", "5173", "8000", "8888"];
const DIRECT = location.protocol === "file:" ||
  (["localhost", "127.0.0.1"].includes(location.hostname) && DEV_PORTS.includes(location.port));
const BOOKING_API = DIRECT ? "http://localhost:8001" : "/api/booking";
const VALIDATION_API = DIRECT ? "http://localhost:8002" : "/api/validation";
