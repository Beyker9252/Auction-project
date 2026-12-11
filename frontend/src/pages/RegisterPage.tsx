import { useState, type FormEvent } from 'react'
import { Navigate } from 'react-router'
import { authApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import { errorMessage } from '../utils/format.ts'

export default function RegisterPage() {
  const { me, login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [passconf, setPassconf] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  // после регистрации выполняется вход и открывается свой профиль
  if (me) return <Navigate to={`/profile/${me.id}`} replace />

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (password !== passconf) return setError('Пароли не совпадают')
    setBusy(true)
    setError('')
    try {
      await authApi.register(username.trim(), password, passconf)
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
        <h1 className="m-0 text-center">Регистрация</h1>

        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Никнейм</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            minLength={3}
            maxLength={32}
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
            minLength={4}
            maxLength={128}
            autoComplete="new-password"
            required
            className="w-full"
          />
        </label>

        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Повтор пароля</span>
          <input
            type="password"
            value={passconf}
            onChange={(e) => setPassconf(e.target.value)}
            minLength={4}
            maxLength={128}
            autoComplete="new-password"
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
          {busy ? 'Регистрация…' : 'Зарегистрироваться'}
        </button>
      </form>
    </div>
  )
}
