import { useQuery } from '@tanstack/react-query'
import { api } from '../services/api'
import { useLive } from '../contexts/LiveContext'
import { WicketAlerts } from './alerts'
import { ballMark } from '../utils/feed'
import type { Ball, InningsCard } from '../types'
import { Card, Empty, ErrorNote, LiveBadge, Loading, TeamLogo } from './ui'

export function useScorecard() {
  // The slow interval is only a safety net; live updates come from the WebSocket.
  // 'always': also run while offline, so the service worker can answer from its saved copy.
  return useQuery({ queryKey: ['scorecard'], queryFn: api.scorecard, refetchInterval: 30000, networkMode: 'always' })
}

export function ScoreHeader() {
  const { status } = useLive()
  const { data, error, isPending, refetch } = useScorecard()
  if (isPending) return <Card><Loading label="Loading match…" /></Card>
  if (!data) return <ErrorNote error={error} retry={() => refetch()} />
  const current = data.current
  if (!current) return <Card><Empty>The match is about to start.</Empty></Card>
  return (
    <Card>
      <div className="mb-3 flex items-center justify-between">
        <LiveBadge status={status} />
        <WicketAlerts />
        <span className="text-xs text-slate-500">Demo T20 · Game {data.game} · Innings {current.innings}</span>
      </div>
      <div className="flex items-center gap-3">
        <TeamLogo name={current.batting_team} />
        <div>
          <p className="font-semibold">{current.batting_team}</p>
          <p className="text-4xl font-bold tabular-nums">
            {current.runs}/{current.wickets}
            <span className="ml-2 text-lg font-normal text-slate-400">({current.overs} ov)</span>
          </p>
        </div>
        <div className="ml-auto flex items-center gap-3 text-right">
          <p className="hidden text-slate-400 sm:block">{current.bowling_team}</p>
          <TeamLogo name={current.bowling_team} />
        </div>
      </div>
      <p className="mt-3 text-sm text-slate-300">
        Run rate {current.legal_balls ? current.run_rate.toFixed(2) : '—'}
        {current.target && ` · Target ${current.target}, need ${Math.max(0, current.target - current.runs)} from ${120 - current.legal_balls}`}
        {current.free_hit && <b className="ml-2 text-amber-300">FREE HIT</b>}
      </p>
      {data.previous_result && <p className="mt-1 text-xs text-slate-500">Last game: {data.previous_result}</p>}
    </Card>
  )
}

export function Players({ card }: { card: InningsCard }) {
  const atCrease = [card.striker, card.non_striker].filter(Boolean) as string[]
  const bowler = card.bowlers.find((b) => b.name === card.bowler)
  return (
    <Card title="At the crease">
      <table className="w-full text-sm">
        <thead className="text-left text-slate-500"><tr><th>Batter</th><th>R</th><th>B</th><th>4s</th><th>6s</th></tr></thead>
        <tbody>
          {atCrease.map((name) => {
            const b = card.batters.find((x) => x.name === name)
            return (
              <tr key={name}>
                <td className="py-1 font-medium">{name}{name === card.striker && <span className="text-emerald-400"> *</span>}</td>
                <td>{b?.runs ?? 0}</td><td>{b?.balls ?? 0}</td><td>{b?.fours ?? 0}</td><td>{b?.sixes ?? 0}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
      <p className="mt-3 border-t border-white/10 pt-3 text-sm">
        <span className="text-slate-500">Bowling: </span><b>{card.bowler}</b>
        <span className="text-slate-400"> {bowler ? `${bowler.wickets}/${bowler.runs} (${bowler.overs})` : 'new over'}</span>
      </p>
    </Card>
  )
}

const tone = (b: Ball) =>
  b.wicket_type ? 'bg-rose-500' : b.runs_bat >= 4 ? 'bg-emerald-500 text-slate-950'
  : b.extra_type ? 'bg-amber-500 text-slate-950' : 'bg-slate-700'

export function RecentBalls() {
  const { balls } = useLive()
  return (
    <Card title="Recent deliveries">
      {balls.length === 0 ? <Empty>Waiting for the next ball…</Empty> : (
        <ol className="flex flex-wrap gap-2">
          {balls.slice(-12).map((b) => (
            <li key={b.seq} title={`Over ${b.overs}`}
              className={`grid h-9 min-w-9 place-items-center rounded-full px-1 text-xs font-bold ${tone(b)}`}>
              {ballMark(b)}
            </li>
          ))}
        </ol>
      )}
    </Card>
  )
}

export function Commentary({ limit }: { limit?: number }) {
  const { balls, status } = useLive()
  const shown = [...balls].reverse().slice(0, limit)
  return (
    <Card title="Ball by ball">
      {shown.length === 0 ? <Empty>{status === 'disconnected' ? 'Disconnected. Reconnecting…' : 'No deliveries yet.'}</Empty> : (
        <ul className="divide-y divide-white/5">
          {shown.map((b) => (
            <li key={b.seq} className="flex gap-3 py-2 text-sm">
              <span className="w-10 shrink-0 tabular-nums text-slate-500">{b.overs}</span>
              <span className={`grid h-7 min-w-7 place-items-center rounded-full px-1 text-xs font-bold ${tone(b)}`}>{ballMark(b)}</span>
              <div className="min-w-0">
                <p>{b.bowler} to {b.batter} · <span className="text-slate-400">{b.score_runs}/{b.score_wickets}</span></p>
                <p className="text-slate-400">
                  {b.commentary ?? <i className="text-slate-600">Commentary coming…</i>}
                  {b.commentary_source === 'gemini' && <span className="ml-1 rounded bg-emerald-500/20 px-1 text-[10px] text-emerald-300">AI</span>}
                </p>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}

export function InningsSummary() {
  const { data } = useQuery({ queryKey: ['summaries'], queryFn: api.summaries, refetchInterval: 60000, networkMode: 'always' })
  const latest = data?.summaries[0]
  if (!latest) return null
  return (
    <Card title="Innings summary">
      <p className="mb-2 text-sm font-semibold">
        Game {latest.game}, innings {latest.innings}: {latest.batting_team} {latest.runs}/{latest.wickets} ({latest.overs})
        {latest.source === 'gemini' && <span className="ml-2 rounded bg-emerald-500/20 px-1 text-[10px] text-emerald-300">AI</span>}
      </p>
      <ul className="list-disc space-y-1 pl-5 text-sm text-slate-300">
        {latest.highlights.map((h) => <li key={h}>{h}</li>)}
      </ul>
    </Card>
  )
}
