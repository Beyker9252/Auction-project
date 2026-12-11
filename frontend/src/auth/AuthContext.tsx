import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from 'react'
import { AUTH_EXPIRED_EVENT, getToken, setToken } from '../api/client.ts'
import { authApi } from '../api/endpoints.ts'
import type { Me } from '../types.ts'

interface Auth {
  me: Me | null
  loading: boolean // идет первая проверка сохраненного токена
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  refresh: () => Promise<void>
}

const AuthContext = createContext<Auth | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null)
  const [loading, setLoading] = useState(() => getToken() !== null)

  const logout = useCallback(() => {
    setToken(null)
    setMe(null)
    setLoading(false)
  }, [])

  const refresh = useCallback(async () => {
    const token = getToken()
    if (!token) return
    try {
      const user = await authApi.me()
      if (getToken() === token) setMe(user)
    } catch {
      // 401 обрабатывается событием AUTH_EXPIRED
      // при недоступном сервере токен сохраняем
    } finally {
      setLoading(false)
    }
  }, [])

  const login = useCallback(
    async (username: string, password: string) => {
      const { access_token } = await authApi.login(username, password)
      setToken(access_token)
      await refresh()
    },
    [refresh],
  )

  useEffect(() => {
    void refresh()
    // Баланс меняется и без действий пользователя (продажа, возврат перебитой ставки)
    const timer = setInterval(() => void refresh(), 5000)
    window.addEventListener(AUTH_EXPIRED_EVENT, logout)
    return () => {
      clearInterval(timer)
      window.removeEventListener(AUTH_EXPIRED_EVENT, logout)
    }
  }, [refresh, logout])

  return <AuthContext value={{ me, loading, login, logout, refresh }}>{children}</AuthContext>
}

export function useAuth(): Auth {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('useAuth вызван вне AuthProvider')
  return auth
}
