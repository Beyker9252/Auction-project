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

  if (user.error) {
    return (
      <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm max-w-2xl mx-auto">
        {user.error}
      </p>
    )
  }

  if (!user.data) {
    return (
      <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm max-w-2xl mx-auto">
        Загрузка…
      </div>
    )
  }

  const { username, id, profile } = user.data

  return (
    <section className="max-w-2xl mx-auto flex flex-col gap-6">
      {/* Карточка профиля */}
      <div className="bg-[#151619] border border-[#222428] rounded-2xl p-6 flex flex-col sm:flex-row items-center sm:items-start gap-6">
        <img
          src={assetUrl(profile.avatar)}
          alt="Аватар"
          width={128}
          height={128}
          className="w-28 h-28 sm:w-32 sm:h-32 rounded-2xl object-cover bg-[#0e0f11] border border-zinc-800 shrink-0"
        />

        <div className="flex-1 flex flex-col items-center sm:items-start text-center sm:text-left gap-2 min-w-0 w-full">
          <div className="flex flex-wrap items-center justify-center sm:justify-start gap-2.5">
            <h1 className="m-0">{username}</h1>
            <span className="bg-[#0e0f11] border border-zinc-800 px-2.5 py-0.5 rounded-md font-mono text-xs text-zinc-500">
              #{id}
            </span>
          </div>

          <p className="text-xs text-zinc-500">Зарегистрирован: {formatDate(profile.registered_at)}</p>

          {profile.about && (
            <p className="text-sm text-zinc-300 bg-[#0e0f11] border border-zinc-800/80 rounded-xl p-3 w-full mt-1 whitespace-pre-wrap">
              {profile.about}
            </p>
          )}

          <nav className="flex flex-wrap items-center gap-3 mt-3 pt-3 border-t border-zinc-800/80 w-full justify-center sm:justify-start">
            <Link
              to={`/profile/${id}/inventory`}
              className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold text-sm transition"
            >
              Инвентарь
            </Link>
            {(me?.is_admin === true || me?.id === id) && (
              <Link
                to={`/profile/${id}/history`}
                className="px-4 py-2 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-200 font-medium text-sm transition"
              >
                История сделок
              </Link>
            )}
          </nav>
        </div>
      </div>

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
    <div className="flex flex-col gap-6">
      {/* Блок периодического подарка */}
      <div className="bg-[#151619] border border-[#222428] rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-col gap-0.5">
          <span className="font-semibold text-zinc-200 text-sm">Периодический подарок</span>
          {wait > 0 ? (
            <span className="text-xs text-zinc-500 font-mono">Доступно через {formatDuration(wait)}</span>
          ) : (
            <span className="text-xs text-emerald-400">Можно забрать прямо сейчас</span>
          )}
        </div>

        <button
          type="button"
          disabled={busy || wait > 0}
          onClick={() => run(userApi.claimGift, 'Подарок получен')}
          className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold text-sm transition"
        >
          Получить подарок
        </button>
      </div>

      {message && (
        <p role="status" className="bg-emerald-950/50 border border-emerald-800/60 text-emerald-300 px-4 py-3 rounded-xl text-sm">
          {message}
        </p>
      )}

      {/* Настройки профиля */}
      <div className="bg-[#151619] border border-[#222428] rounded-2xl p-6 flex flex-col gap-5">
        <h2 className="m-0">Настройки профиля</h2>

        <div className="flex flex-col sm:flex-row sm:items-end gap-3">
          <label className="flex-1 flex flex-col gap-1.5 text-sm text-zinc-400">
            <span>Новый аватар (png, jpg, webp)</span>
            <input
              type="file"
              accept=".png,.jpg,.jpeg,.webp"
              disabled={busy}
              onChange={(e) => {
                const file = e.target.files?.[0]
                if (file) void run(() => userApi.uploadAvatar(file), 'Аватар обновлён')
                e.target.value = ''
              }}
              className="file:mr-3 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-zinc-800 file:text-zinc-200 hover:file:bg-zinc-700 cursor-pointer"
            />
          </label>

          <button
            type="button"
            disabled={busy}
            onClick={() => run(userApi.deleteAvatar, 'Аватар удалён')}
            className="px-4 py-2 rounded-lg bg-red-950/50 hover:bg-red-900/70 border border-red-800/60 text-red-300 text-sm font-medium shrink-0 transition"
          >
            Удалить аватар
          </button>
        </div>

        <div className="flex flex-col gap-3">
          <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
            <span>О себе</span>
            <textarea
              value={text}
              maxLength={500}
              rows={3}
              onChange={(e) => setText(e.target.value)}
              className="w-full resize-y"
            />
          </label>

          <button
            type="button"
            disabled={busy}
            onClick={() => run(() => userApi.updateAbout(text), 'Сохранено')}
            className="self-start px-5 py-2 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-100 font-medium text-sm transition"
          >
            Сохранить
          </button>
        </div>

        <div className="pt-4 border-t border-zinc-800/80">
          <Link
            to="/logout"
            className="inline-block text-sm font-medium text-red-400 hover:text-red-300 transition"
          >
            Выйти из аккаунта
          </Link>
        </div>
      </div>
    </div>
  )
}

