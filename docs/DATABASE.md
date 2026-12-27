# Database schema (migration 0001)

All tables have `created_at` and `updated_at` (timestamptz). IDs are UUID unless stated.

| Table | Columns | Constraints and indexes |
|-------|---------|-------------------------|
| users | id, email, name, password_hash, role | UNIQUE(email, stored lowercase); CHECK role in (fan, admin) |
| matches | id TEXT ('demo'), team_a, team_b, status, current_game, last_seq BIGINT | PK id |
| innings | id, match_id FK, game_no, innings_no, batting_team, bowling_team, runs, wickets, legal_balls, target, status, striker, non_striker, bowler, free_hit | UNIQUE(match_id, game_no, innings_no); CHECK innings_no in (1,2), wickets 0..10, legal_balls 0..120 |
| balls | id, match_id FK, innings_id FK, seq BIGINT, over_no, ball_in_over, is_legal, batter, non_striker, bowler, runs_bat, runs_extra, extra_type, wicket_type, dismissed, score_runs, score_wickets, legal_balls_after | UNIQUE(match_id, seq); FK(innings_id, match_id) to innings; INDEX(innings_id, over_no, seq); CHECK wides and no-balls are not legal |
| predictions | id, user_id FK, innings_id FK, over_no, bucket | UNIQUE(user_id, innings_id, over_no); CHECK bucket, over_no 1..20; INDEX(innings_id, over_no) |
| prediction_scores | id, prediction_id FK, actual_runs, actual_bucket, points | UNIQUE(prediction_id); CHECK points in (0,3,10) |
| chat_messages | id, match_id FK, user_id FK, text VARCHAR(280) | INDEX(match_id, created_at) |
| ai_commentary | id, ball_id FK, text, source, status, attempts, next_attempt_at | UNIQUE(ball_id); INDEX(status, next_attempt_at) |

`matches.id` is text because the contract requires the id `demo`.
Leaderboard = SUM(points) over prediction_scores joined to predictions; no separate table to drift.

Migration 0002 adds `innings_summaries` (unique per innings) and `push_subscriptions` (unique endpoint).
