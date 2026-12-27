import { AskPanel, Chat, Leaderboard, PredictionPanel } from '../components/fan'
import { Commentary, InningsSummary, Players, RecentBalls, ScoreHeader, useScorecard } from '../components/match'

export default function Live() {
  const { data } = useScorecard()
  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <div className="min-w-0 space-y-4">
        <ScoreHeader />
        <RecentBalls />
        {data?.current && <Players card={data.current} />}
        <InningsSummary />
        <Commentary limit={12} />
      </div>
      <div className="min-w-0 space-y-4">
        <PredictionPanel />
        <Leaderboard limit={5} />
        <Chat />
        <AskPanel />
      </div>
    </div>
  )
}
