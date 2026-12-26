import type { ReactNode } from 'react'
import { AlertTriangle, Loader2, WifiOff } from 'lucide-react'
import type { FeedStatus } from '../types'

export function Card({ title, children, className = '' }: { title?: string; children: ReactNode; className?: string }) {
  return (
    <section className={`rounded-2xl border border-white/10 bg-gradient-to-b from-slate-900 to-slate-900/60 p-4 shadow-lg ${className}`}>
      {title && <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">{title}</h2>}
      {children}
    </section>
  )
}

export function Loading({ label = 'Loading…' }: { label?: string }) {
  return (
    <p role="status" className="flex items-center justify-center gap-2 p-6 text-slate-400">
      <Loader2 className="h-4 w-4 animate-spin" /> {label}
    </p>
  )
}

export function Empty({ children }: { children: ReactNode }) {
  return <p className="p-4 text-center text-sm text-slate-500">{children}</p>
}

export function ErrorNote({ error, retry }: { error: unknown; retry?: () => void }) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-2 rounded-xl border border-rose-500/30 bg-rose-500/10 p-3 text-sm text-rose-200">
      <AlertTriangle className="h-4 w-4 shrink-0" />
      <span>{error instanceof Error ? error.message : 'Something went wrong'}</span>
      {retry && <button onClick={retry} className="ml-auto underline">Try again</button>}
    </div>
  )
}

export function LiveBadge({ status }: { status: FeedStatus }) {
  if (status === 'disconnected') {
    return (
      <span role="status" className="flex items-center gap-1.5 text-xs font-semibold text-amber-400">
        <WifiOff className="h-3.5 w-3.5" /> Reconnecting…
      </span>
    )
  }
  const live = status === 'live'
  return (
    <span role="status" className={`flex items-center gap-1.5 text-xs font-semibold ${live ? 'text-emerald-400' : 'text-slate-400'}`}>
      <span className={`h-2 w-2 rounded-full ${live ? 'animate-pulse bg-emerald-400' : 'bg-slate-500'}`} />
      {live ? 'LIVE' : 'Connecting…'}
    </span>
  )
}

export function TeamLogo({ name }: { name: string }) {
  const initials = name.split(' ').map((w) => w[0]).join('')
  const color = name.startsWith('Madurai') ? 'from-emerald-400 to-teal-700' : 'from-sky-400 to-indigo-700'
  return (
    <span aria-hidden className={`grid h-11 w-11 shrink-0 place-items-center rounded-full bg-gradient-to-br ${color} font-bold`}>
      {initials}
    </span>
  )
}

export const button = 'rounded-xl bg-emerald-500 px-4 py-2 font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50'
export const input = 'w-full rounded-xl border border-white/10 bg-slate-950 px-3 py-2 outline-none focus:border-emerald-400'
