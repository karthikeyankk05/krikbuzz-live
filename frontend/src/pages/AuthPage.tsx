import { useState, type FormEvent } from 'react'
import { useMutation } from '@tanstack/react-query'
import { Link, Navigate } from 'react-router-dom'
import { api } from '../services/api'
import { useAuth } from '../contexts/AuthContext'
import { button, Card, ErrorNote, input } from '../components/ui'

export default function AuthPage({ mode }: { mode: 'login' | 'signup' }) {
  const { user, signIn } = useAuth()
  const [form, setForm] = useState({ name: '', email: '', password: '' })
  const signup = mode === 'signup'
  const submit = useMutation({
    mutationFn: () => (signup ? api.signup(form) : api.login({ email: form.email, password: form.password })),
    onSuccess: signIn,
  })
  if (user) return <Navigate to="/live" replace />

  const field = (name: keyof typeof form, label: string, type: string, extra: object = {}) => (
    <label className="block text-sm text-slate-300">{label}
      <input className={`mt-1 ${input}`} type={type} required value={form[name]} {...extra}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })} />
    </label>
  )

  return (
    <div className="mx-auto max-w-sm py-8">
      <Card>
        <h1 className="mb-4 text-2xl font-bold">{signup ? 'Create your account' : 'Log in'}</h1>
        <form onSubmit={(e: FormEvent) => { e.preventDefault(); submit.mutate() }} className="space-y-3">
          {signup && field('name', 'Name', 'text', { maxLength: 50 })}
          {field('email', 'Email', 'email', { autoComplete: 'email' })}
          {field('password', 'Password', 'password', signup ? { minLength: 8, maxLength: 72, autoComplete: 'new-password' } : { autoComplete: 'current-password' })}
          {submit.error && <ErrorNote error={submit.error} />}
          <button className={`w-full ${button}`} disabled={submit.isPending}>
            {submit.isPending ? 'Please wait…' : signup ? 'Sign up' : 'Log in'}
          </button>
        </form>
        <p className="mt-3 text-center text-sm text-slate-400">
          {signup ? <>Have an account? <Link className="text-emerald-400" to="/login">Log in</Link></>
            : <>New here? <Link className="text-emerald-400" to="/signup">Sign up</Link></>}
        </p>
      </Card>
    </div>
  )
}
