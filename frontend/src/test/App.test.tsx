import { act, cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'
import App from '../App'
import { mergeBalls } from '../utils/feed'
import type { Ball } from '../types'

class FakeSocket {
  static instances: FakeSocket[] = []
  onopen?: () => void
  onclose: (() => void) | null = null
  onmessage?: (e: { data: string }) => void
  constructor(public url: string) { FakeSocket.instances.push(this) }
  close() { this.onclose?.() }
}

const card = { id: 'demo', game: 1, last_seq: 200, current: null, innings: [], recent_balls: [], previous_result: null }
const ball = (seq: number): Ball => ({
  id: String(seq), seq, game: 1, innings: 1, over_no: 1, ball_in_over: 1, overs: '0.1', batter: 'A', bowler: 'B',
  runs_bat: 4, runs_extra: 0, extra_type: null, wicket_type: null, dismissed: null, score_runs: 4,
  score_wickets: 0, commentary: null, commentary_source: null,
})

function stubFetch(handler: (path: string) => Response) {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => handler(new URL(url).pathname)))
}
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status })

beforeEach(() => {
  FakeSocket.instances = []
  vi.stubGlobal('WebSocket', FakeSocket)
  stubFetch((path) => json(path.endsWith('/chat') ? { messages: [] } : path.endsWith('/leaderboard') ? { leaderboard: [] } : path.endsWith('/summaries') ? { summaries: [] } : card))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals(); window.history.pushState({}, '', '/') })

test('balls are deduplicated and ordered', () => {
  const merged = mergeBalls([ball(2), ball(3)], [ball(1), ball(3)])
  expect(merged.map((b) => b.seq)).toEqual([1, 2, 3])
})

test('reconnects from the last ball received', async () => {
  window.history.pushState({}, '', '/commentary')
  render(<App />)
  await vi.waitFor(() => expect(FakeSocket.instances).toHaveLength(1))
  expect(FakeSocket.instances[0].url).toContain('since=80')
  act(() => {
    FakeSocket.instances[0].onopen?.()
    FakeSocket.instances[0].onmessage?.({ data: JSON.stringify({ type: 'ball', seq: 201, ball: ball(201) }) })
  })
  expect(screen.getByText(/B to A/)).toBeTruthy()
  act(() => FakeSocket.instances[0].close())
  expect(screen.getByText(/Disconnected|Reconnecting/)).toBeTruthy()
  await vi.waitFor(() => expect(FakeSocket.instances).toHaveLength(2), { timeout: 3000 })
  expect(FakeSocket.instances[1].url).toContain('since=201')
})

test('empty leaderboard and login error are shown', async () => {
  window.history.pushState({}, '', '/leaderboard')
  render(<App />)
  expect(await screen.findByText(/No predictions yet/)).toBeTruthy()
  cleanup()
  stubFetch((path) => path.endsWith('/login') ? json({ detail: 'Invalid email or password' }, 401) : json({ ...card, messages: [] }))
  window.history.pushState({}, '', '/login')
  render(<App />)
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'a@b.co' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'wrong' } })
  fireEvent.click(screen.getByRole('button', { name: 'Log in' }))
  expect(await screen.findByText('Invalid email or password')).toBeTruthy()
})
