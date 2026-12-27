import { useSyncExternalStore } from 'react'
import { Link, NavLink, Outlet } from 'react-router-dom'
import { Radio } from 'lucide-react'
import { useAuth } from '../contexts/AuthContext'
import { useLive } from '../contexts/LiveContext'
import { LiveBadge } from '../components/ui'

const LINKS = [
  ['/live', 'Live'], ['/commentary', 'Commentary'], ['/predictions', 'Predictions'],
  ['/leaderboard', 'Leaderboard'], ['/chat', 'Chat'], ['/ask', 'Ask'],
]

function onConnectivity(changed: () => void) {
  window.addEventListener('online', changed)
  window.addEventListener('offline', changed)
  return () => { window.removeEventListener('online', changed); window.removeEventListener('offline', changed) }
}

function OfflineBanner() {
  const online = useSyncExternalStore(onConnectivity, () => navigator.onLine)
  if (online) return null
  return <p role="status" className="bg-amber-500/15 px-4 py-2 text-center text-sm text-amber-300">You are offline. Scores shown are the last ones saved on this device.</p>
}

export default function AppLayout() {
  const { user, signOut } = useAuth()
  const { status } = useLive()
  const links = user?.role === 'admin' ? [...LINKS, ['/admin', 'Admin']] : LINKS
  return (
    <div className="min-h-screen bg-slate-950 text-white">
      <header className="sticky top-0 z-10 border-b border-white/10 bg-slate-950/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-3 px-4 py-3">
          <Link to="/" className="flex items-center gap-2 text-lg font-bold"><Radio className="h-5 w-5 text-emerald-400" /> Krikbuzz Live</Link>
          <div className="ml-auto"><LiveBadge status={status} /></div>
          {user ? <button onClick={signOut} className="text-sm text-slate-300 hover:text-white">Log out</button>
            : <Link to="/login" className="text-sm text-emerald-400">Log in</Link>}
        </div>
        <nav className="mx-auto flex max-w-6xl gap-1 overflow-x-auto px-3 pb-2">
          {links.map(([to, label]) => (
            <NavLink key={to} to={to} className={({ isActive }) => `whitespace-nowrap rounded-lg px-3 py-1.5 text-sm ${isActive ? 'bg-emerald-500/15 text-emerald-300' : 'text-slate-400 hover:text-white'}`}>{label}</NavLink>
          ))}
        </nav>
      </header>
      <OfflineBanner />
      <main className="mx-auto max-w-6xl px-4 py-5"><Outlet /></main>
    </div>
  )
}
