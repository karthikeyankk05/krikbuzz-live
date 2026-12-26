import type { Ball } from '../types'

/** Merge balls by sequence number: no duplicates, always in order, bounded size. */
export function mergeBalls(current: Ball[], incoming: Ball[], keep = 240): Ball[] {
  const bySeq = new Map(current.map((b) => [b.seq, b]))
  for (const ball of incoming) {
    const old = bySeq.get(ball.seq)
    bySeq.set(ball.seq, { ...ball, commentary: ball.commentary ?? old?.commentary ?? null,
      commentary_source: ball.commentary_source ?? old?.commentary_source ?? null })
  }
  return [...bySeq.values()].sort((a, b) => a.seq - b.seq).slice(-keep)
}

export function ballMark(ball: Ball): string {
  if (ball.wicket_type) return 'W'
  if (ball.extra_type === 'wide') return `${ball.runs_extra}wd`
  if (ball.extra_type === 'no_ball') return `${ball.runs_extra + ball.runs_bat}nb`
  if (ball.extra_type === 'bye') return `${ball.runs_extra}b`
  if (ball.extra_type === 'leg_bye') return `${ball.runs_extra}lb`
  return ball.runs_bat === 0 ? '•' : String(ball.runs_bat)
}
