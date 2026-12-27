import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { api, WS_URL } from '../services/api'
import { mergeBalls } from '../utils/feed'
import type { Ball, ChatMessage, FeedStatus } from '../types'

type Live = { status: FeedStatus; balls: Ball[]; messages: ChatMessage[]; addMessage: (m: ChatMessage) => void }

const LiveContext = createContext<Live | null>(null)
const HISTORY = 120

/** One WebSocket shared by every page. Reconnects with ?since= so no ball is missed. */
export function LiveProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [status, setStatus] = useState<FeedStatus>('connecting')
  const [balls, setBalls] = useState<Ball[]>([])
  const [messages, setMessages] = useState<ChatMessage[]>([])

  const addMessage = (m: ChatMessage) =>
    setMessages((old) => (old.some((x) => x.id === m.id) ? old : [...old, m].slice(-100)))

  useEffect(() => {
    let socket: WebSocket | null = null
    let timer: ReturnType<typeof setTimeout> | undefined
    let watchdog: ReturnType<typeof setTimeout> | undefined
    let refresh: ReturnType<typeof setTimeout> | undefined
    let lastSeq: number | null = null
    let attempt = 0
    let stopped = false

    const retry = () => {
      if (stopped) return
      setStatus('disconnected')
      // Exponential backoff with jitter, so thousands of fans do not reconnect at once.
      const delay = Math.min(10000, 500 * 2 ** attempt++) + Math.random() * 500
      timer = setTimeout(connect, delay)
    }

    // No ball or ping for 40 s means the connection is silently dead.
    const armWatchdog = () => {
      clearTimeout(watchdog)
      watchdog = setTimeout(() => socket?.close(), 40000)
    }

    async function connect() {
      try {
        if (lastSeq === null) {
          const card = await api.scorecard()
          if (stopped) return
          lastSeq = Math.max(0, card.last_seq - HISTORY)
          // Shows the last saved deliveries even when offline (served by the service worker).
          setBalls((old) => mergeBalls(old, card.recent_balls))
        }
        const history = await api.chat()
        if (stopped) return
        history.messages.forEach(addMessage)
      } catch {
        return retry()
      }
      socket = new WebSocket(`${WS_URL}/ws?matchId=demo&since=${lastSeq}`)
      socket.onopen = () => { attempt = 0; setStatus('live'); armWatchdog() }
      socket.onclose = () => { clearTimeout(watchdog); retry() }
      socket.onmessage = (event) => {
        armWatchdog()
        const message = JSON.parse(event.data)
        if (message.type === 'ball') {
          lastSeq = Math.max(lastSeq ?? 0, message.seq)
          setBalls((old) => mergeBalls(old, [message.ball]))
          // Coalesce refreshes: a replay delivers many balls at once.
          refresh ??= setTimeout(() => {
            refresh = undefined
            queryClient.invalidateQueries({ queryKey: ['scorecard'] })
            queryClient.invalidateQueries({ queryKey: ['leaderboard'] })
            queryClient.invalidateQueries({ queryKey: ['predictions'] })
          }, 300)
        } else if (message.type === 'commentary') {
          setBalls((old) => old.map((b) => b.seq === message.seq
            ? { ...b, commentary: message.text, commentary_source: message.source } : b))
        } else if (message.type === 'summary') {
          queryClient.invalidateQueries({ queryKey: ['summaries'] })
        } else if (message.type === 'chat') {
          addMessage(message.message)
        }
      }
    }

    connect()
    return () => {
      stopped = true
      clearTimeout(timer); clearTimeout(watchdog); clearTimeout(refresh)
      if (socket) { socket.onclose = null; socket.close() }
    }
  }, [queryClient])

  return <LiveContext.Provider value={{ status, balls, messages, addMessage }}>{children}</LiveContext.Provider>
}

export function useLive(): Live {
  const live = useContext(LiveContext)
  if (!live) throw new Error('LiveProvider is missing')
  return live
}
