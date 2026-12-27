import { useQuery } from '@tanstack/react-query'
import { AskPanel, Chat, Leaderboard, PredictionPanel } from '../components/fan'
import { Commentary, InningsSummary, ScoreHeader } from '../components/match'
import { Card, Empty, ErrorNote, Loading } from '../components/ui'
import { useAuth } from '../contexts/AuthContext'
import { api } from '../services/api'

const Page = ({ children }: { children: React.ReactNode }) => <div className="mx-auto max-w-2xl space-y-4">{children}</div>

export const CommentaryPage = () => <Page><ScoreHeader /><InningsSummary /><Commentary /></Page>
export const LeaderboardPage = () => <Page><Leaderboard /></Page>
export const ChatPage = () => <Page><ScoreHeader /><Chat /></Page>
export const AskPage = () => <Page><ScoreHeader /><AskPanel /></Page>

function History() {
  const { user } = useAuth()
  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['predictions', user?.id], queryFn: api.myPredictions, enabled: Boolean(user) })
  if (!user) return null
  return (
    <Card title="Your predictions">
      {isPending ? <Loading /> : !data ? <ErrorNote error={error} retry={() => refetch()} />
        : data.predictions.length === 0 ? <Empty>You have not predicted an over yet.</Empty> : (
          <ul className="divide-y divide-white/5 text-sm">
            {data.predictions.map((p) => (
              <li key={p.id} className="flex justify-between gap-2 py-2">
                <span>Game {p.game}, innings {p.innings}, over {p.over}: <b>{p.bucket}</b></span>
                <span className="text-slate-400">{p.status === 'scored' ? `${p.actual_runs} runs, +${p.points}` : p.status}</span>
              </li>
            ))}
          </ul>
        )}
    </Card>
  )
}

export const PredictionsPage = () => <Page><ScoreHeader /><PredictionPanel /><History /></Page>
