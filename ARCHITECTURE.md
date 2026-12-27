# Architecture

Status: built and tested locally. Redis is not implemented.

```
React (Vercel)
   | REST            | WebSocket /ws
   v                 v
FastAPI (one process)
   routers -> services -> SQLAlchemy -> PostgreSQL (Neon)
   simulator task --commit--> hub --> client queues
   AI worker task <-- pending commentary rows --> Gemini
```

Layers: routers handle HTTP only, services hold rules and transactions, models map tables.
Database access is synchronous SQLAlchemy: simpler to follow. FastAPI runs `def` routes in a thread
pool, and background tasks will call the database through `asyncio.to_thread`.
The scoring engine is a pure function (state + outcome -> new state), so it is testable without a database.

## Simulator
Every 2.5 s (margin under the 3 s limit):
1. Begin a transaction and `SELECT ... FOR UPDATE` the match row (a second writer waits).
2. Run the scoring engine; `seq = last_seq + 1`.
3. Insert the ball, update the innings, `last_seq` and a pending commentary row. Commit.
4. Only then wake the broadcaster, which reads new balls from the database and publishes them.

A session advisory lock elects one simulator. State lives in the database, so a restart resumes
from the last commit. A crash between 3 and 4 loses only the broadcast; the ball is replayable.

## WebSocket fan-out
Each client has a bounded queue and its own sender task, so a slow client cannot delay others.
A full queue closes that socket (1013) and the client reconnects with its last `seq`.
The server pings regularly and drops dead connections.

## Reconnect replay
A *race condition* here means a ball committed between "read history" and "start listening" is lost.
1. Register the client's queue first; live balls start buffering.
2. Read balls with `seq > since` and send them in order, remembering `last_sent`.
3. Drain the queue: skip `seq <= last_sent`; if `seq > last_sent + 1`, fetch the gap from the database.

## Predictions
The POST locks the match row, checks the target over has no ball, and inserts. The same lock is used
by the simulator, so a prediction cannot slip in while the over starts. UNIQUE(user_id, innings_id,
over_no) blocks duplicates. When an over completes, scores are written in the ball's transaction:
exact 10, adjacent 3, otherwise 0.

## AI
- Commentary: a worker batches the balls of an over, sends only ball fields, expects JSON keyed by
  `seq`, retries with backoff on transient errors and 429, then uses a template marked `template`.
  It never runs inside the ball transaction.
- Ask: match the question to a supported intent, query PostgreSQL, give Gemini only those facts.
  Unsupported or missing data returns "not available". If Gemini fails, answer from the facts
  directly. Grounding lowers the risk of invented statistics; tests also check numbers in the answer.
- Moderation: structured {"allowed": bool, "category": str}. Anything unparsable fails closed.
  User text is treated as data, not instructions.

## Two instances
Balls: each instance reads committed balls from PostgreSQL and serves only its own sockets, so no
fan gets a ball twice and a lost Redis message cannot lose a ball. With `REDIS_URL` set, Redis
pub/sub wakes the other instances and carries chat, commentary and summary messages, and rate
limits are shared. One advisory lock keeps a single simulator, which also sends notifications.

## Features added after the core
- Every ball gets a template line at once; AI lines replace them in batches. Requests are spread
  over the day, so an AI line can arrive several minutes after its ball.
- Innings summaries: facts are computed from stored balls; AI text containing other numbers is rejected.
- Offline: a service worker saves the app and public match data only, never logged-in data.
- Push: only known browser push services are accepted as endpoints; at most one alert a minute.
- Voice uses the browser's speech recognition (not available in every browser).

## Current bottlenecks
One process does REST, sockets, simulation and AI. The hub caps connections at 1,000 (not load
tested at that size). Sync database calls share a small thread pool and connection pool.
`since=0` returns the whole history, and the scorecard is recomputed from balls per request.

## 100,000 concurrent fans
First to break: fan-out from one event loop (100,000 sends per ball, ~40,000/s), plus memory and
file descriptors. Next: a reconnect storm, where thousands of replay queries hit the database.
Changes: a separate stateless WebSocket gateway tier behind a load balancer, a message broker,
recent balls cached in memory or Redis for replay, reconnect jitter, REST snapshots behind a CDN,
and the simulator and AI workers as separate services.
