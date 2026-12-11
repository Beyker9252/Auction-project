import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { assetUrl } from '../api/client.ts'
import { userApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import { useLoad } from '../hooks/useLoad.ts'
import { useNow } from '../hooks/useNow.ts'
import type { Me } from '../types.ts'
import { errorMessage, formatDate, formatDuration, parseUtc } from '../utils/format.ts'

const GIFT_COOLDOWN_MS = 2 * 3600 * 1000 // GIFT_COOLDOWN в backend/config.py

export default function ProfilePage() {
  const { userId = '' } = useParams()
  const { me } = useAuth()
  const user = useLoad(`user-${userId}`, () => userApi.detail(userId))

  if (user.error) return <p role="alert">{user.error}</p>
  if (!user.data) return <p>Загрузка…</p>
  const { username, id, profile } = user.data

  return (
    <section>
      <img src={assetUrl(profile.avatar)} alt="Аватар" width={128} height={128} />
      <h1>{username}</h1>
      <p>{id}</p>
      <p>Зарегистрирован: {formatDate(profile.registered_at)}</p>
      {profile.about && <p>{profile.about}</p>}
      <nav>
        <Link to={`/profile/${id}/inventory`}>Инвентарь</Link>
	{(me?.is_admin === true || me?.id === id) && (
          <>
	    {' '}
	    <Link to={`/profile/${id}/history`}>История сделок</Link>
	  </>
	)}
      </nav>
      {me?.id === id && <OwnProfile me={me} about={profile.about ?? ''} onChanged={user.reload} />}
    </section>
  )
}

function OwnProfile({ me, about, onChanged }: { me: Me; about: string; onChanged: () => Promise<void> }) {
  const { refresh } = useAuth()
  const now = useNow()
  const [text, setText] = useState(about)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)
  const wait = me.last_gift ? parseUtc(me.last_gift) + GIFT_COOLDOWN_MS - now : 0

  async function run(action: () => Promise<unknown>, success: string) {
    setBusy(true)
    setMessage('')
    try {
      await action()
      await Promise.all([refresh(), onChanged()])
      setMessage(success)
    } catch (e) {
      setMessage(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <button
        type="button"
        disabled={busy || wait > 0}
        onClick={() => run(userApi.claimGift)}
      >
        Получить подарок
      </button>
      {wait > 0 && <span> доступно через {formatDuration(wait)}</span>}
      {message && <p role="status">{message}</p>}

      <h2>Настройки профиля</h2>
      <label>
        Новый аватар (png, jpg, webp)
        <input
          type="file"
          accept=".png,.jpg,.jpeg,.webp"
          disabled={busy}
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) void run(() => userApi.uploadAvatar(file), 'Аватар обновлён')
            e.target.value = ''
          }}
        />
      </label>
      <button type="button" disabled={busy} onClick={() => run(userApi.deleteAvatar, 'Аватар удалён')}>
        Удалить аватар
      </button>
      <label>
        О себе
        <textarea value={text} maxLength={500} onChange={(e) => setText(e.target.value)} />
      </label>
      <button type="button" disabled={busy} onClick={() => run(() => userApi.updateAbout(text), 'Сохранено')}>
        Сохранить
      </button>
      <p>
        <Link to="/logout">Выйти из аккаунта</Link>
      </p>
    </>
  )
}
