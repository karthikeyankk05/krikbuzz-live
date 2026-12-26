import { useMutation } from '@tanstack/react-query'
import { Navigate } from 'react-router-dom'
import { ScoreHeader, useScorecard } from '../components/match'
import { button, Card, ErrorNote, LiveBadge, Loading } from '../components/ui'
import { useAuth } from '../contexts/AuthContext'
import { useLive } from '../contexts/LiveContext'
import { api } from '../services/api'

export default function Admin() {
  const { user, loading } = useAuth()
  const { status, balls } = useLive()
  const { data } = useScorecard()
  const simulate = useMutation({ mutationFn: api.simulate })

  if (loading) return <Loading />
  // Convenience only: the server checks the role on every admin request.
  if (user?.role !== 'admin') return <Navigate to="/live" replace />

  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <ScoreHeader />
      <Card title="Feed health">
        <LiveBadge status={status} />
        <p className="mt-2 text-sm text-slate-300">Last ball in database: {data?.last_seq ?? '—'} · Last received here: {balls.at(-1)?.seq ?? '—'}</p>
      </Card>
      <Card title="Simulator">
        <p className="mb-3 text-sm text-slate-400">The match runs by itself. These add extra deliveries.</p>
        <div className="flex gap-2">
          <button className={button} disabled={simulate.isPending} onClick={() => simulate.mutate(1)}>Bowl 1 ball</button>
          <button className={button} disabled={simulate.isPending} onClick={() => simulate.mutate(6)}>Bowl 6 balls</button>
        </div>
        {simulate.data && <p className="mt-2 text-sm text-emerald-300">Added {simulate.data.balls.length} delivery(ies).</p>}
        {simulate.error && <ErrorNote error={simulate.error} />}
      </Card>
    </div>
  )
}
