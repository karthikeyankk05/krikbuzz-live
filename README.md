# Krikbuzz Live

A real-time cricket match centre with AI commentary, predictions, fan chat and "Ask the Match",
driven by an always-running simulated T20 match (fictional teams and players).

- **Live app:** https://krikbuzz-live-qluk.onrender.com
- **API health:** https://krikbuzz-live-api-g1yu.onrender.com/api/health

> Hosted on free tiers. After 15 idle minutes the backend sleeps, so the **first visit can take
> about a minute**. The simulator then resumes from the last stored ball.

![Live match centre](docs/screenshots/live.png)

| Landing | Mobile |
|---------|--------|
| ![Landing](docs/screenshots/landing.png) | ![Mobile](docs/screenshots/mobile.png) |

## Test login

| Role | Email | Password |
|------|-------|----------|
| Fan | `demo.fan@example.com` | `KrikbuzzDemo2026` |

You can also sign up with a new account. The admin account is created from the server's
`ADMIN_EMAIL` and `ADMIN_PASSWORD` variables, and its password is not published.

## Feature status

| Requirement | Status |
|-------------|--------|
| M1 Auth with fan and admin roles, enforced on the server | Done |
| M2 Sequenced ball storage and scorecard | Done |
| M3 WebSocket fan-out and replay after reconnect | Done. 50 clients on the live link: p95 414 ms |
| M4 Next-over predictions, locking, scoring, leaderboard | Done |
| M5 Fan chat, 5 messages per 10 s, AI moderation (fails closed) | Done |
| M6 AI commentary and Ask the Match | Done. A template line appears first; the AI line can replace it minutes later |
| M7 Responsive UI with loading, empty and error states | Done. No full screen-reader audit |
| G1 Redis pub/sub for 2+ instances | Built and tested locally. Not enabled on the live deployment |
| G2 Innings summary with 3 highlights | Done |
| Wicket push notifications | Built. Delivery to a real device not yet verified |
| Installable app with offline scorecard | Done. Tested in a desktop browser, not installed on a phone |
| Voice "Ask the Match" | Built. Depends on browser speech recognition; not verified with a microphone |

## API

| Method | Path | Access |
|--------|------|--------|
| GET | `/api/health` | public |
| POST | `/api/auth/signup`, `/api/auth/login` | public |
| GET | `/api/matches`, `/api/matches/{id}/balls?since={seq}`, `/api/matches/{id}/leaderboard` | public |
| POST | `/api/matches/{id}/predictions`, `/chat`, `/ask` | logged in |
| POST | `/api/matches/{id}/simulate` | admin |
| WS | `/ws?matchId=demo&since={seq}` | public |

More detail: [docs/API.md](docs/API.md).

## Setup

Needs Python 3.12, Node 22 and PostgreSQL 16+ (or Neon).

Backend:

    cd backend
    python3.12 -m venv .venv
    source .venv/bin/activate        # Windows: py -3.12 -m venv .venv ; .venv\Scripts\activate
    pip install -r requirements-dev.txt
    cp .env.example .env             # Windows: copy .env.example .env
    # edit .env
    alembic upgrade head
    uvicorn app.main:app --reload

Frontend:

    cd frontend
    npm install
    cp .env.example .env
    npm run dev                      # http://localhost:5173

## Environment variables

Placeholders are in [backend/.env.example](backend/.env.example) and
[frontend/.env.example](frontend/.env.example).

| Name | Meaning | Default |
|------|---------|---------|
| DATABASE_URL | App database (Neon pooled URL) | required |
| DIRECT_DATABASE_URL | Unpooled URL for migrations and the simulator lock | DATABASE_URL |
| JWT_SECRET | 32+ random characters | required |
| JWT_EXPIRE_MINUTES | Token lifetime | 1440 |
| ADMIN_EMAIL, ADMIN_PASSWORD | First admin (password 12+) | none |
| ALLOWED_ORIGINS | Frontend origins, comma separated | http://localhost:5173 |
| SIMULATOR_ENABLED, TICK_SECONDS | Simulator switch and speed (max 3) | true, 2.5 |
| GEMINI_API_KEY, GEMINI_MODEL | AI access | none, gemini-3.5-flash-lite |
| AI_DAILY_COMMENTARY_BUDGET | Commentary requests per day, spread evenly | 300 |
| AI_DAILY_SUMMARY_BUDGET | AI summaries per day, spread evenly | 100 |
| REDIS_URL | Needed only for 2+ instances | none |
| VAPID_PUBLIC_KEY, VAPID_PRIVATE_KEY | Wicket notifications (`python scripts/make_vapid_keys.py`) | none |
| VAPID_SUBJECT | `mailto:` contact sent to push services | mailto:admin@example.com |
| VITE_API_URL | Frontend: backend URL (public, no secrets) | http://localhost:8000 |

Without a Gemini key: template commentary, database-only answers, and chat is refused.

## Tests

    cd backend
    export TEST_DATABASE_URL=postgresql://USER:PASSWORD@HOST/krikbuzz_test   # tables are DROPPED
    export TEST_REDIS_URL=redis://localhost:6379/1                           # optional
    python -m pytest -rs
    cd ../frontend && npm test && npm run build

Last local run: 66 backend tests and 3 frontend tests passed.

Live run on 27 Dec 2026 (50 clients, 30 s, from one laptop): 12 balls, 600 deliveries, every ball
to every client, no gaps or duplicates, latency p50 62 ms, p95 414 ms, max 422 ms.

Load test: `python scripts/load_test.py ws://localhost:8000 --clients 50 --seconds 30`

## AI usage log

**Inside the product:** Google Gemini writes commentary lines and innings summaries, phrases
Ask the Match answers from database facts, and moderates chat.

**Building the product:** Claude (Anthropic) was used as the coding assistant and wrote most of
the code, tests and documentation.

| Date (2026) | What Claude did | What I did |
|-------------|-----------------|------------|
| 25 Dec | Built the backend and frontend from my specification | Gave the specification |
| 26 Dec | Helped with setup and deployment problems; checked the live site | Set up Neon and Gemini keys, ran it locally, pushed to GitHub, deployed on Render |
| 27 Dec | Added summaries, push, offline mode, voice, Redis; wrote docs | Deployed the update and added the notification keys |

## Documents

[Architecture](ARCHITECTURE.md) · [Deployment](docs/DEPLOYMENT.md) · [API](docs/API.md) ·
[Database](docs/DATABASE.md) · [Troubleshooting](docs/TROUBLESHOOTING.md) ·
[Analysis](docs/ANALYSIS.md) · [Checklist](REQUIREMENTS.md) · [Test plan](TEST_PLAN.md)
