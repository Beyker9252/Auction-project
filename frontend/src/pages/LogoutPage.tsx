import { useEffect } from 'react'
import { Navigate } from 'react-router'
import { useAuth } from '../auth/AuthContext.tsx'

// Сервер не хранит сессии: выход - удаление токена в браузере
export default function LogoutPage() {
  const { me, logout } = useAuth()
  useEffect(logout, [logout])
  return me ? (
    <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm max-w-md mx-auto mt-8">
      Выход…
    </div>
  ) : (
    <Navigate to="/" replace />
  )
}

