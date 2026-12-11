import { Link, useLocation } from 'react-router'
import { assetUrl } from '../api/client.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import { formatMoney } from '../utils/format.ts'
import Notifications from './Notifications.tsx'

export default function Header() {
  const { me, loading } = useAuth()
  const { pathname } = useLocation()

  return (
    <header className="sticky top-0 z-40 w-full bg-[#151619] border-b border-[#222428]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
        <nav aria-label="Разделы" className="flex items-center gap-6">
          <Link to="/" className="flex items-center gap-2.5 group">
            <img
              src="/logo.jpeg"
              alt="На главную"
              width={32}
              height={32}
              className="w-8 h-8 rounded-lg object-cover ring-1 ring-zinc-700 group-hover:ring-amber-500 transition"
            />
            <span className="font-bold text-zinc-100 tracking-wide hidden sm:inline group-hover:text-amber-400 transition">
              Маркет
            </span>
          </Link>

          {pathname.replace(/\/$/, '') !== '/catalog' && (
            <Link
              to="/catalog"
              className="text-sm font-medium text-zinc-400 hover:text-zinc-100 capitalize transition"
            >
              Справочник
            </Link>
          )}
        </nav>

        <nav aria-label="Пользователь" className="flex items-center gap-4">
          {me ? (
            <>
              <span className="bg-[#0e0f11] border border-zinc-800 px-3 py-1.5 rounded-lg text-xs sm:text-sm font-mono font-semibold text-amber-400">
                {formatMoney(me.balance)}
              </span>

              <Notifications />

              <Link
                to={`/profile/${me.id}`}
                className="flex items-center gap-2.5 pl-2.5 pr-1.5 py-1 rounded-full bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-800 transition"
              >
                <span className="text-sm font-medium text-zinc-200 max-w-[100px] truncate">
                  {me.username}
                </span>
                <img
                  src={assetUrl(me.profile.avatar)}
                  alt=""
                  width={32}
                  height={32}
                  className="w-7 h-7 rounded-full object-cover bg-zinc-950"
                />
              </Link>
            </>
          ) : (
            !loading && (
              <div className="flex items-center gap-2">
                <Link
                  to="/login"
                  className="px-3 py-1.5 text-sm font-medium text-zinc-400 hover:text-white transition"
                >
                  Войти
                </Link>
                <Link
                  to="/register"
                  className="px-3.5 py-1.5 text-sm font-semibold rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 transition"
                >
                  Регистрация
                </Link>
              </div>
            )
          )}
        </nav>
      </div>
    </header>
  )
}

