import { useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Send } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { useLive } from '../contexts/LiveContext'
import { useScorecard } from './match'
import { MicButton, speak } from './voice'
import { button, Card, Empty, ErrorNote, input, Loading } from './ui'

function SignInHint({ to }: { to: string }) {
  return <Empty><Link to="/login" className="text-emerald-400 underline">Log in</Link> to {to}.</Empty>
}

export function PredictionPanel() {
  const { user } = useAuth()
  const { data } = useScorecard()
  const client = useQueryClient()
  const current = data?.current
  // The next over that has not started. A wide can start an over without a legal ball.
  const { balls } = useLive()
  const started = [...(data?.recent_balls ?? []), ...balls]
    .filter((b) => b.game === data?.game && b.innings === current?.innings)
    .map((b) => b.over_no)
  const over = Math.max(Math.ceil((current?.legal_balls ?? 0) / 6), ...started) + 1
  const mine = useQuery({ queryKey: ['predictions', user?.id], queryFn: api.myPredictions, enabled: Boolean(user) })
  const picked = mine.data?.predictions.find(
    (p) => p.game === data?.game && p.innings === current?.innings && p.over === over)
  const playing = mine.data?.predictions.find(
    (p) => p.game === data?.game && p.innings === current?.innings && p.over === over - 1 && p.status === 'open')
  const submit = useMutation({
    mutationFn: (bucket: string) => api.predict(current!.innings, over, bucket),
    onSettled: () => client.invalidateQueries({ queryKey: ['predictions'] }),
  })

  return (
    <Card title="Next-over prediction">
      {!user ? <SignInHint to="predict" /> : !current ? <Loading /> : over > 20 ? <Empty>No more overs in this innings.</Empty> : (
        <>
          {playing && (
            <p className="mb-2 text-sm text-emerald-300">Your pick for over {playing.over}, now in play: <b>{playing.bucket}</b></p>
          )}
          <p className="mb-3 text-sm text-slate-300">How many runs in over {over}?</p>
          <div className="grid grid-cols-3 gap-2">
            {['0-5', '6-10', '11+'].map((bucket) => (
              <button key={bucket} disabled={Boolean(picked) || submit.isPending} onClick={() => submit.mutate(bucket)}
                className={`rounded-xl border py-2 font-semibold ${picked?.bucket === bucket
                  ? 'border-emerald-400 bg-emerald-400/20' : 'border-white/10 hover:border-emerald-400 disabled:opacity-40'}`}>
                {bucket}
              </button>
            ))}
          </div>
          <p className="mt-2 text-xs text-slate-500">
            {picked ? 'Locked in. You cannot change it.' : 'Exact: 10 points. One range off: 3 points.'}
          </p>
          {submit.error && <ErrorNote error={submit.error} />}
        </>
      )}
    </Card>
  )
}

export function Leaderboard({ limit }: { limit?: number }) {
  const { user } = useAuth()
  const { data, error, isPending, refetch } = useQuery({
    queryKey: ['leaderboard'], queryFn: api.leaderboard, refetchInterval: 30000 })
  return (
    <Card title="Fan leaderboard">
      {isPending ? <Loading /> : !data ? <ErrorNote error={error} retry={() => refetch()} />
        : data.leaderboard.length === 0 ? <Empty>No predictions yet. Be the first.</Empty> : (
          <table className="w-full text-sm">
            <thead className="text-left text-slate-500"><tr><th>#</th><th>Fan</th><th>Exact</th><th>Near</th><th className="text-right">Points</th></tr></thead>
            <tbody>
              {data.leaderboard.slice(0, limit).map((r) => (
                <tr key={r.user_id} className={r.user_id === user?.id ? 'text-emerald-300' : ''}>
                  <td className="py-1">{r.rank}</td><td>{r.name}</td><td>{r.exact}</td><td>{r.adjacent}</td>
                  <td className="text-right font-bold">{r.points}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
    </Card>
  )
}

export function Chat() {
  const { user } = useAuth()
  const { messages, addMessage, status } = useLive()
  const [text, setText] = useState('')
  const send = useMutation({
    mutationFn: api.sendChat,
    onSuccess: (message) => { addMessage(message); setText('') },
  })
  const submit = (e: FormEvent) => { e.preventDefault(); if (text.trim()) send.mutate(text.trim()) }

  return (
    <Card title="Match chat">
      {status === 'disconnected' && <p className="mb-2 text-xs text-amber-400">Disconnected: new messages will appear after reconnecting.</p>}
      {messages.length === 0 ? <Empty>No messages yet.</Empty> : (
        // column-reverse keeps the newest message in view without scripting.
        <ul className="flex max-h-72 flex-col-reverse gap-2 overflow-y-auto">
          {[...messages].reverse().map((m) => (
            <li key={m.id} className="text-sm">
              <b className="text-emerald-300">{m.name}</b>
              <span className="ml-2 text-xs text-slate-500">{new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
              <p className="break-words">{m.text}</p>
            </li>
          ))}
        </ul>
      )}
      {user ? (
        <form onSubmit={submit} className="mt-3 flex gap-2">
          <input aria-label="Message" className={input} maxLength={280} value={text} onChange={(e) => setText(e.target.value)} placeholder="Great shot!" />
          <button aria-label="Send" className={button} disabled={send.isPending || !text.trim()}><Send className="h-4 w-4" /></button>
        </form>
      ) : <SignInHint to="chat" />}
      {send.error && <div className="mt-2"><ErrorNote error={send.error} /></div>}
    </Card>
  )
}

const SUGGESTIONS = ['Who is the top scorer?', 'What is the run rate?', 'Who is bowling?', 'What happened in the previous over?']

export function AskPanel() {
  const { user } = useAuth()
  const [question, setQuestion] = useState('')
  const ask = useMutation({ mutationFn: api.ask })
  const submit = (e: FormEvent) => { e.preventDefault(); if (question.trim()) ask.mutate(question.trim()) }

  return (
    <Card title="Ask the Match">
      {!user ? <SignInHint to="ask questions" /> : (
        <>
          <div className="mb-3 flex flex-wrap gap-2">
            {SUGGESTIONS.map((s) => (
              <button key={s} onClick={() => { setQuestion(s); ask.mutate(s) }} className="rounded-full border border-white/10 px-3 py-1 text-xs hover:border-emerald-400">{s}</button>
            ))}
          </div>
          <form onSubmit={submit} className="flex gap-2">
            {/* Spoken questions get a spoken answer. */}
            <MicButton onText={(said) => { setQuestion(said); ask.mutate(said, { onSuccess: (r) => speak(r.answer) }) }} />
            <input aria-label="Question" className={input} maxLength={300} value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="How many wickets have fallen?" />
            <button className={button} disabled={ask.isPending || !question.trim()}>Ask</button>
          </form>
          {ask.isPending && <Loading label="Checking the scorebook…" />}
          {ask.data && !ask.isPending && <p aria-live="polite" className="mt-3 rounded-xl bg-slate-950 p-3 text-sm">{ask.data.answer}</p>}
          {ask.error && <div className="mt-3"><ErrorNote error={ask.error} /></div>}
        </>
      )}
    </Card>
  )
}
