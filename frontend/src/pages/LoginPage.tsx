import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router'
import { useAuth } from '../auth/AuthContext.tsx'
import { errorMessage } from '../utils/format.ts'

export default function LoginPage() {
  const { me, login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (me) return <Navigate to="/" replace />

  async function submit(event: FormEvent) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(username.trim(), password)
    } catch (e) {
      setError(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="max-w-md mx-auto mt-8">
      <form
        onSubmit={submit}
        className="bg-[#151619] border border-[#222428] rounded-2xl p-6 sm:p-8 flex flex-col gap-5 shadow-xl"
      >
        <h1 className="m-0 text-center">Вход</h1>

        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Никнейм</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            autoComplete="username"
            required
            className="w-full"
          />
        </label>

        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Пароль</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            required
            className="w-full"
          />
        </label>

        {error && (
          <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
            {error}
          </p>
        )}

        <button type="submit" disabled={busy} className="w-full py-2.5 mt-1">
          {busy ? 'Вход…' : 'Войти'}
        </button>
      </form>
    </div>
  )
}

