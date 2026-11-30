# Prompt2Web – AI Website Code Generator

Turn a plain-English prompt into HTML, CSS and JavaScript using Google Gemini.
Preview it live, edit it, refine it with AI, fix errors, and download it as files or a ZIP.

The backend also serves the website, so one Render link opens the landing page.

**Stack:** HTML/CSS/JS frontend · Python FastAPI backend · Gemini API · Vercel + Render hosting

```
prompt2web/
├── backend/   FastAPI app (routes, schemas, prompts, Gemini service)
├── frontend/  index.html, css/style.css, js/config.js, js/app.js
├── render.yaml  (Render deployment config)
└── .vscode/     (Live Server + debugger settings)
```

## Run locally (VS Code)

1. Get a free API key at https://aistudio.google.com → "Get API key".
2. Open the `prompt2web` folder in VS Code. Install the **Live Server** and **Python** extensions.
3. Backend: open a terminal (Ctrl+`) and run:
   ```bash
   cd backend
   python -m venv venv
   # Windows PowerShell: venv\Scripts\Activate.ps1   |  macOS/Linux: source venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env        # Windows: copy .env.example .env
   # open backend/.env and paste your GEMINI_API_KEY
   uvicorn app.main:app --reload
   ```
   Check http://127.0.0.1:8000/health → `"api_key_configured": true`. API docs: http://127.0.0.1:8000/docs
4. Frontend: right-click `frontend/index.html` → **Open with Live Server** (port 5500).
   (No extension? `cd frontend && python -m http.server 5500`, then open http://localhost:5500)

## Deploy

### 1. Push to GitHub
```bash
git init && git add . && git commit -m "Prompt2Web"
# create an empty repo on github.com, then:
git remote add origin https://github.com/<you>/prompt2web.git
git branch -M main && git push -u origin main
```
Check first that `git status` does **not** list `.env`.

### 2. Backend on Render
1. render.com → **New → Web Service** → connect your GitHub repo.
2. Root Directory: `backend` · Runtime: Python · Build: `pip install -r requirements.txt`
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips="*"`
4. Environment variables: `GEMINI_API_KEY` (your key), `GEMINI_MODEL=gemini-3.8-flash`, `PYTHON_VERSION=3.11.9`,
   `ALLOWED_ORIGINS=http://localhost:5500` (you will add the Vercel URL in step 4).
5. Deploy and copy the URL, e.g. `https://prompt2web-backend.onrender.com`. Open `/health` to confirm.

### 3. Frontend on Vercel
1. Edit `frontend/js/config.js`: put your Render URL in place of `https://YOUR-BACKEND-NAME.onrender.com`. Commit and push.
2. vercel.com → **Add New → Project** → import the repo → set **Root Directory** to `frontend`
   → Framework Preset **Other** → Deploy.
3. Copy your site URL, e.g. `https://prompt2web.vercel.app`.

### 4. Allow the frontend (CORS)
In Render → Environment, set
`ALLOWED_ORIGINS=https://prompt2web.vercel.app,http://localhost:5500` (no trailing slash) and let it redeploy.

Notes: Render's free tier sleeps after ~15 min idle, so the first request can take 30–60 s.

## Security features
- API key only in backend environment variables (never in frontend code)
- Pydantic validation and length limits on every input, plus a request-size limit
- Rate limiting per IP (default 10 requests/minute)
- Generated code runs in `<iframe sandbox="allow-scripts">` (no access to the app, cookies or storage)
- Strict JSON parsing with repair/retry; AI output is validated before use
- CORS allow-list; internal errors are logged, never shown to users

## Endpoints
| Method | Path | Body |
|--------|------|------|
| POST | /generate | `{"prompt": "..."}` |
| POST | /refine | `{"code": {html,css,js}, "instruction": "..."}` |
| POST | /fix | `{"code": {html,css,js}, "error_message": "..."}` |
| GET | /health | – |
