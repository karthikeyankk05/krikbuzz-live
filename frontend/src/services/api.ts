import type { Ball, ChatMessage, LeaderRow, PredictionRow, Scorecard, Summary, User } from '../types'

export const API_URL = (import.meta.env.VITE_API_URL ?? 'http://localhost:8000').replace(/\/$/, '')
export const WS_URL = API_URL.replace(/^http/, 'ws')
const TOKEN_KEY = 'krikbuzz.token'

export const tokenStore = {
  get: () => { try { return localStorage.getItem(TOKEN_KEY) } catch { return null } },
  set: (token: string | null) => {
    try {
      if (token) localStorage.setItem(TOKEN_KEY, token)
      else localStorage.removeItem(TOKEN_KEY)
    } catch { /* private mode: stay signed in only until reload */ }
  },
}

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

async function request<T>(path: string, body?: unknown): Promise<T> {
  const headers: Record<string, string> = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  let response: Response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method: body === undefined ? 'GET' : 'POST', headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. Check your connection.')
  }
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const detail = data?.detail
    const message = typeof detail === 'string' ? detail
      : Array.isArray(detail) ? detail.map((d) => `${d.loc?.at(-1)}: ${d.msg}`).join('. ')
      : 'Something went wrong'
    throw new ApiError(response.status, message)
  }
  return data as T
}

const match = '/api/matches/demo'

export const api = {
  health: () => request<{ status: string }>('/api/health'),
  signup: (body: { email: string; password: string; name: string }) =>
    request<{ token: string; user: User }>('/api/auth/signup', body),
  login: (body: { email: string; password: string }) =>
    request<{ token: string; user: User }>('/api/auth/login', body),
  me: () => request<{ user: User }>('/api/auth/me'),
  scorecard: () => request<Scorecard>(match),
  balls: (since: number) => request<{ balls: Ball[] }>(`${match}/balls?since=${since}`),
  chat: () => request<{ messages: ChatMessage[] }>(`${match}/chat`),
  sendChat: (text: string) => request<ChatMessage>(`${match}/chat`, { text }),
  leaderboard: () => request<{ leaderboard: LeaderRow[] }>(`${match}/leaderboard`),
  myPredictions: () => request<{ predictions: PredictionRow[] }>(`${match}/predictions/me`),
  predict: (innings: number, over: number, bucket: string) =>
    request(`${match}/predictions`, { innings, over, bucket }),
  ask: (question: string) => request<{ answer: string }>(`${match}/ask`, { question }),
  summaries: () => request<{ summaries: Summary[] }>(`${match}/summaries`),
  pushKey: () => request<{ key: string | null }>('/api/push/key'),
  subscribe: (sub: unknown) => request('/api/push/subscribe', sub),
  unsubscribe: (endpoint: string) => request('/api/push/unsubscribe', { endpoint }),
  simulate: (count: number) => request<{ balls: Ball[] }>(`${match}/simulate`, { count }),
}
