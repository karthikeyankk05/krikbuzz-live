import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { api, ApiError, tokenStore } from '../services/api'
import type { User } from '../types'

type Auth = {
  user: User | null
  loading: boolean
  signIn: (result: { token: string; user: User }) => void
  signOut: () => void
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(() => Boolean(tokenStore.get()))

  useEffect(() => {
    if (!tokenStore.get()) return
    api.me()
      .then((r) => setUser(r.user))
      .catch((e) => { if (e instanceof ApiError && e.status === 401) tokenStore.set(null) })
      .finally(() => setLoading(false))
  }, [])

  const signIn = (result: { token: string; user: User }) => { tokenStore.set(result.token); setUser(result.user) }
  const signOut = () => { tokenStore.set(null); setUser(null) }

  return <AuthContext.Provider value={{ user, loading, signIn, signOut }}>{children}</AuthContext.Provider>
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('AuthProvider is missing')
  return auth
}
