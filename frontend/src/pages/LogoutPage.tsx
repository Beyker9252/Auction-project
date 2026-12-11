import { useEffect } from 'react'
import { Navigate } from 'react-router'
import { useAuth } from '../auth/AuthContext.tsx'

// Сервер не хранит сессии: выход - удаление токена в браузере
export default function LogoutPage() {
  const { me, logout } = useAuth()
  useEffect(logout, [logout])
  return me ? <p>Выход…</p> : <Navigate to="/" replace />
}
