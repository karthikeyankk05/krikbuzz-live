# Deployment (Neon + Render + Vercel)

These steps have not been run by the author of this code; dashboard labels may differ slightly.

## 1. GitHub
    git init && git add . && git status      # confirm no .env file is listed
    git commit -m "feat: Krikbuzz Live"
    git branch -M main
    git remote add origin https://github.com/YOUR_NAME/krikbuzz-live.git
    git push -u origin main

## 2. Neon
Create a project (Singapore region, near Render). Copy two connection strings: pooled
(host contains `-pooler`) and direct. `start.sh` creates the tables.

## 3. Render (backend)
New > Blueprint > select the repository (`render.yaml`). Enter:
- `DATABASE_URL`: pooled URL. `DIRECT_DATABASE_URL`: direct URL.
- `ADMIN_EMAIL`, `ADMIN_PASSWORD` (12+ characters).
- `GEMINI_API_KEY` from Google AI Studio.
- `ALLOWED_ORIGINS`: your Vercel URL (set after step 4, no trailing path).

Check `https://YOUR-API.onrender.com/api/health`.

## 4. Vercel (frontend)
Import the repository, set Root Directory to `frontend` (framework: Vite), add
`VITE_API_URL=https://YOUR-API.onrender.com`, deploy. Then update `ALLOWED_ORIGINS` on Render.
Changing `VITE_API_URL` later needs a redeploy.

## 5. Keep it awake
Render free services sleep after 15 minutes without inbound traffic. Add a monitor (for example
UptimeRobot or cron-job.org) that requests `/api/health` every 10 minutes.

## Cost warning
A 24/7 simulator keeps Neon awake. The free 100 CU-hours last about 400 hours (16.7 days) at
0.25 CU. Deploy shortly before evaluation, watch Neon usage, or upgrade.
To pause the match, set `SIMULATOR_ENABLED=false`.

## Gemini quota
Set `AI_DAILY_COMMENTARY_BUDGET` below the daily limit AI Studio shows for your model, leaving
room for chat moderation and Ask (they share the quota). After the budget is spent, commentary
uses templates, which have no "AI" tag. At 400, AI commentary covers only part of each day.
The counter resets if the server restarts.

## 6. Verify
    python backend/scripts/load_test.py wss://YOUR-API.onrender.com --clients 50 --seconds 30
Then: sign up, predict, send a chat message, send an abusive one (expect rejection), use Ask,
and check that new commentary lines show the "AI" tag.
