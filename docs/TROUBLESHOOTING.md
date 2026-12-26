# Troubleshooting
| Symptom | Likely cause and fix |
|---------|----------------------|
| Server exits: JWT_SECRET must be at least 32 characters | Set a long random JWT_SECRET |
| Server exits: ADMIN_EMAIL belongs to a fan account | Use a different admin email |
| "Set DATABASE_URL" | backend/.env is missing, or you are not in backend/ |
| Browser shows "Cannot reach the server" | Wrong VITE_API_URL, API asleep, or origin not in ALLOWED_ORIGINS |
| Header stays "Reconnecting" | WebSocket refused: ALLOWED_ORIGINS must match the page origin exactly (localhost and 127.0.0.1 differ) |
| Chat returns 503 | Moderation unavailable: check GEMINI_API_KEY, GEMINI_MODEL and quota. Intended fail-closed behaviour |
| No "AI" tag on commentary | No key, budget used up, or quota errors (see server log) |
| No new balls | SIMULATOR_ENABLED is false, or DIRECT_DATABASE_URL is a pooled URL |
| Database tests skipped | Set TEST_DATABASE_URL to a database ending in _test |
