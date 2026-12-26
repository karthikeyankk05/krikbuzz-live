import { Link } from 'react-router-dom'
import { MessageCircle, Radio, Sparkles, Trophy } from 'lucide-react'
import { button, Card } from '../components/ui'

const FEATURES = [
  { icon: Radio, title: 'Ball-by-ball, live', text: 'Every delivery pushed to you, with catch-up after a dropped connection.' },
  { icon: Trophy, title: 'Predict the next over', text: 'Score points and climb the fan leaderboard.' },
  { icon: MessageCircle, title: 'Fan chat', text: 'Moderated match talk in real time.' },
  { icon: Sparkles, title: 'Ask the Match', text: 'Answers taken from the scorebook, plus AI commentary.' },
]

export default function Landing() {
  return (
    <div className="space-y-8 py-8">
      <div className="space-y-4 text-center">
        <h1 className="bg-gradient-to-r from-white to-emerald-300 bg-clip-text text-4xl font-extrabold text-transparent sm:text-6xl">
          Feel every ball.
        </h1>
        <p className="mx-auto max-w-xl text-slate-400">A demo T20 match that never stops. The teams and players are fictional.</p>
        <Link to="/live" className={`inline-block ${button}`}>Open the match centre</Link>
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {FEATURES.map(({ icon: Icon, title, text }) => (
          <Card key={title}><Icon className="mb-2 h-6 w-6 text-emerald-400" /><h3 className="font-semibold">{title}</h3><p className="mt-1 text-sm text-slate-400">{text}</p></Card>
        ))}
      </div>
    </div>
  )
}
