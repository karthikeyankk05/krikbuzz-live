# Specification analysis

## Technical risks
Figures checked on 2026-12-25. Re-check before deploying.

| # | Risk | Detail | Plan |
|---|------|--------|------|
| R1 | Neon free compute runs out | Free plan: 100 CU-hours/project/month. A 24/7 simulator stops Neon scaling to zero. 0.25 CU x 730 h = 182.5 CU-hours, so 100 lasts about 400 h (16.7 days). | Deploy close to evaluation, or pay (about $19/month at $0.106/CU-hour). |
| R2 | Gemini quota | One ball every 2.5 s = 34,560 balls/day. Free limits are per project and vary by model; third-party reports show about 15 requests/min and as low as 500/day for Flash-Lite. Check AI Studio. | One request per over (up to 5,760/day), daily budget, quota reserved for moderation and Ask, labelled template fallback. Full 24/7 AI coverage may need billing. |
| R3 | Host sleeps | Render free spins down after 15 min without inbound traffic; wake takes about 1 min. 750 h/month covers one always-on service. | External ping of /api/health every 10 min, or a paid instance. |
| R4 | Storage | Neon free: 1 GB. Estimate (not measured): ~600 B per ball with commentary and indexes = ~21 MB/day, ~48 days. | Measure in Phase 11. Never delete balls silently. |
| R5 | Two simulators | Duplicate or skipped sequence numbers. | Advisory lock for leadership, row lock on the match, UNIQUE(match_id, seq). |
| R6 | Multiple web workers | An in-memory hub only reaches its own sockets. | Exactly one Uvicorn worker until Redis is added. |
| R7 | Neon pooled connection | Transaction pooling breaks session advisory locks. | Simulator uses the direct (unpooled) URL. |
| R8 | Replay-to-live race | Balls arrive while history is being read. | Subscribe first, then replay, then drain and dedupe. |
| R9 | Unbounded replay | since=0 returns everything, as the contract requires, and grows daily. | Read in pages of 500 internally; the UI asks only for recent balls. |

## Ambiguities and the decision taken
| Question | Decision |
|----------|----------|
| A finite match vs "always live" | T20 games repeat under id `demo`. `seq` never resets. |
| Meaning of `innings` in predictions | 1 or 2 of the current game. Between games, the next game. |
| Is `over` 0- or 1-based? | 1-based (1 to 20). |
| Which overs can be predicted? | Any over of the current game that has not started. |
| Can an unlocked prediction be changed? | No. A second POST returns 409. |
| When does an over start? | When its first delivery is saved, legal or not. |
| Over cut short by innings end | Scored on runs made. An over never started is void. |
| Adjacent buckets | 0-5 with 6-10, and 6-10 with 11+. |
| Body of /simulate | Optional {"count": 1..6}, default 1. |
| Which routes need login? | Predictions, chat and ask. Match reads are public. |
| Moderation provider down | 503, message not saved. 422 is for blocked content (and invalid input). |
| Other WebSocket messages | `ball` keeps the exact shape. `chat`, `commentary`, `ping` are extra types. |
| Ties on the leaderboard | Competition ranking: 1, 1, 3. |

## Minimum viable deployment
Browser -> Vercel (static React). Browser -> one Render web service (FastAPI: REST, WebSocket,
simulator, AI worker in one process) -> Neon PostgreSQL. The AI worker calls Gemini.
No Redis at first. Nothing depends on your computer once deployed.
