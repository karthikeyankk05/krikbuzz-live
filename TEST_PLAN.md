# Test plan and results

Run: see README. Results below are from a local PostgreSQL 16.

| Area | Test file |
|------|-----------|
| Config, CORS, health | test_config.py, test_health.py |
| Schema constraints, migration up/down | test_database.py |
| Scoring rules, 300 random innings | test_engine.py |
| Signup, login, hashing, JWT, admin 403, throttling | test_auth.py |
| Parallel writers, innings changes, replay, mid-replay balls, two clients | test_live.py |
| Predictions, ties, chat, moderation, Ask, commentary | test_engagement.py |
| Ball merging, reconnect with since, error and empty states | frontend/src/test/App.test.tsx |
| 50 clients | backend/scripts/load_test.py |

Local load test (50 clients, 40 s): 800 deliveries, no gaps or duplicates,
latency p50 12 ms, p95 17 ms, max 19 ms. Local numbers say nothing about internet latency.

Not covered: real Gemini behaviour, a deployed environment, Neon, most frontend components,
tablet layout, and concurrent prediction requests (protected by a row lock and unique constraint).

Added: test_features.py (player questions, summaries, push rules, Redis; set TEST_REDIS_URL).
Checked in a local browser: summary, voice button shown, offline reload. Not checked: real push
delivery, microphone input, installing on a phone.
