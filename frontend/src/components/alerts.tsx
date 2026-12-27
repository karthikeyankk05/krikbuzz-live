import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Bell, BellOff } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../contexts/AuthContext'

const supported = () => 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window

const toBytes = (key: string) =>
  Uint8Array.from(atob(key.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0))

/** Opt-in wicket notifications. Hidden unless the browser and the server both support them. */
export function WicketAlerts() {
  const { user } = useAuth()
  const [on, setOn] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const { data } = useQuery({ queryKey: ['push-key'], queryFn: api.pushKey, enabled: Boolean(user) && supported(), staleTime: Infinity })

  useEffect(() => {
    if (!user || !supported()) return
    navigator.serviceWorker.getRegistration()
      .then((r) => r?.pushManager.getSubscription())
      .then((s) => setOn(Boolean(s)))
      .catch(() => setOn(false))
  }, [user])

  if (!user || !data?.key || !supported()) return null

  async function toggle() {
    setBusy(true)
    setNote('')
    try {
      const registration = await navigator.serviceWorker.ready
      const existing = await registration.pushManager.getSubscription()
      if (on && existing) {
        await api.unsubscribe(existing.endpoint)
        await existing.unsubscribe()
        setOn(false)
      } else {
        if ((await Notification.requestPermission()) !== 'granted') {
          setNote('Notifications are blocked in your browser.')
          return
        }
        const subscription = existing ?? await registration.pushManager.subscribe({
          userVisibleOnly: true, applicationServerKey: toBytes(data!.key!),
        })
        await api.subscribe(subscription.toJSON())
        setOn(true)
      }
    } catch (error) {
      setNote(error instanceof Error ? error.message : 'Could not change notifications.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <span className="flex items-center gap-2 text-xs">
      <button onClick={toggle} disabled={busy} aria-pressed={on} className="flex items-center gap-1 text-slate-300 hover:text-emerald-300 disabled:opacity-50">
        {on ? <Bell className="h-3.5 w-3.5 text-emerald-400" /> : <BellOff className="h-3.5 w-3.5" />}
        Wicket alerts
      </button>
      {note && <span role="alert" className="text-amber-400">{note}</span>}
    </span>
  )
}
