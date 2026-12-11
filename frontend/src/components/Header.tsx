import { Link, useLocation } from 'react-router'
import { assetUrl } from '../api/client.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import { formatMoney } from '../utils/format.ts'
import Notifications from './Notifications.tsx'

export default function Header() {
  const { me, loading } = useAuth()
  const { pathname } = useLocation()

  return (
    <header>
      <nav aria-label="Разделы">
        <Link to="/">
          <img src="/logo.jpeg" alt="На главную" width={32} height={32} />
        </Link>
        {pathname.replace(/\/$/, '') !== '/catalog' && <Link to="/catalog">справочник</Link>}
      </nav>

      <nav aria-label="Пользователь">
        {me ? (
          <>
            <span>Баланс: {formatMoney(me.balance)}</span>
            <Notifications />
            <Link to={`/profile/${me.id}`}>
              <span>{me.username}</span>
              <img src={assetUrl(me.profile.avatar)} alt="" width={32} height={32} />
            </Link>
          </>
        ) : (
          !loading && (
            <>
              <Link to="/register">Регистрация</Link> <Link to="/login">Логин</Link>
            </>
          )
        )}
      </nav>
    </header>
  )
}
