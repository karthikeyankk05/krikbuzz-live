# API

Interactive documentation: run the backend and open `/docs`.
Send `Authorization: Bearer <token>` on protected routes.

| Endpoint | Auth | Success | Errors | Module |
|----------|------|---------|--------|--------|
| GET /api/health | none | {"status":"ok"} | | main |
| POST /api/auth/signup | none | {token, user} | 409, 422 | auth |
| POST /api/auth/login | none | {token, user} | 401, 422 | auth |
| GET /api/matches | none | {"matches":[...]} | | matches |
| GET /api/matches/{id}/balls?since= | none | {"balls":[...]} ascending | 404, 422 | matches |
| WS /ws?matchId=&since= | none | {"type":"ball","seq":n,"ball":{}} | close 1008 | websocket |
| POST /api/matches/{id}/predictions | fan | 201 prediction | 401, 404, 409, 422 | predictions |
| GET /api/matches/{id}/leaderboard | none | {"leaderboard":[...]} | 404 | leaderboard |
| POST /api/matches/{id}/chat | fan | 201 message | 401, 422, 429, 503 | chat |
| POST /api/matches/{id}/ask | fan | {"answer":"..."} | 401, 404, 422, 429 | assistant |
| POST /api/matches/{id}/simulate | admin | {"balls":[...]} | 401, 403, 404 | admin |

Additional: GET /api/auth/me, GET /api/matches/{id} (scorecard snapshot),
GET /api/matches/{id}/chat (history), GET /api/matches/{id}/predictions/me (history).

Bodies:
- signup `{"email","password" (8-72),"name"}`; login `{"email","password"}`
- predictions `{"innings":1,"over":5,"bucket":"6-10"}`
- chat `{"text"}` (max 280); ask `{"question"}` (max 300); simulate optional `{"count":1..6}`

Limits: login/signup 20 per minute per address, login 10 per minute per account, chat 5 per
10 seconds, ask 5 per minute.

WebSocket messages: `ball` `{type,seq,ball}`, `commentary` `{type,seq,text,source}`,
`chat` `{type,message}`, `ping`.

Added endpoints: `GET /api/matches/{id}/summaries`, `GET /api/push/key`,
`POST /api/push/subscribe` and `/unsubscribe` (login required). WebSocket also sends `summary`.
