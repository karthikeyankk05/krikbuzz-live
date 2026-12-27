export type User = { id: string; email: string; name: string; role: 'fan' | 'admin' }

export type Ball = {
  id: string; seq: number; game: number; innings: number; over_no: number; ball_in_over: number
  overs: string; batter: string; bowler: string; runs_bat: number; runs_extra: number
  extra_type: string | null; wicket_type: string | null; dismissed: string | null
  score_runs: number; score_wickets: number; commentary: string | null; commentary_source: string | null
}

export type Batter = { name: string; runs: number; balls: number; fours: number; sixes: number; out: string | null }
export type Bowler = { name: string; overs: string; runs: number; wickets: number }

export type InningsCard = {
  innings: number; batting_team: string; bowling_team: string; status: string; runs: number
  wickets: number; overs: string; legal_balls: number; run_rate: number; target: number | null
  striker: string | null; non_striker: string | null; bowler: string | null; free_hit: boolean
  batters: Batter[]; bowlers: Bowler[]
}

export type Scorecard = {
  id: string; team_a: string; team_b: string; status: string; game: number; last_seq: number
  current: InningsCard | null; innings: InningsCard[]; previous_result: string | null; recent_balls: Ball[]
}

export type ChatMessage = { id: string; user_id: string; name: string; text: string; created_at: string }
export type LeaderRow = {
  rank: number; user_id: string; name: string; points: number; exact: number; adjacent: number; predictions: number
}
export type PredictionRow = {
  id: string; game: number; innings: number; over: number; bucket: string
  status: 'open' | 'scored' | 'void'; actual_runs: number | null; points: number | null
}

export type FeedStatus = 'connecting' | 'live' | 'disconnected'

export type Summary = {
  game: number; innings: number; batting_team: string; runs: number; wickets: number; overs: string
  highlights: string[]; source: 'gemini' | 'template'
}
