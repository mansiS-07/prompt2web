// Where the backend lives.
// - On your computer (localhost / 127.0.0.1) it uses the local FastAPI server.
// - After deploying, replace the Render URL below with your real one (no trailing slash).
const API_BASE = ["localhost", "127.0.0.1"].includes(location.hostname)
  ? "http://127.0.0.1:8000"
  : "https://YOUR-BACKEND-NAME.onrender.com";
