import { useState } from 'react'
import { notificationApi } from '../api/endpoints.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { errorMessage, formatDate } from '../utils/format.ts'

export default function Notifications() {
  const [open, setOpen] = useState(false)
  const [error, setError] = useState('')
  const unread = useLoad('unread', notificationApi.unreadCount, 5000)
  const list = useLoad(open ? 'notifications' : null, notificationApi.list, 5000)

  async function run(action: () => Promise<unknown>) {
    setError('')
    try {
      await action()
      await Promise.all([unread.reload(), list.reload()])
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  async function toggle() {
    if (open) {
      setOpen(false)
      // При закрытии все уведомления считаются прочитанными
      await run(notificationApi.readAll)
    } else {
      setOpen(true)
    }
  }

  return (
    <div className="relative">
      <button
        type="button"
        onClick={toggle}
        aria-expanded={open}
        aria-label="Уведомления"
        className={`relative inline-flex items-center justify-center p-2 rounded-lg border transition ${
          open
            ? 'bg-zinc-800 border-zinc-700'
            : 'bg-[#1c1d21] hover:bg-zinc-800 border-zinc-800'
        }`}
      >
        <img src="/notification.jpeg" alt="" className="w-5 h-5 object-contain rounded-xs" />
        {unread.data ? (
          <span className="absolute -top-1.5 -right-1.5 min-w-[18px] h-[18px] px-1 rounded-full bg-amber-500 text-zinc-950 font-mono text-[11px] font-bold flex items-center justify-center shadow">
            {unread.data}
          </span>
        ) : null}
      </button>

      {open && (
        <>
          {/* Невидимая подложка для закрытия по клику мимо */}
          <div className="fixed inset-0 z-40" onClick={toggle} />

          <div
            role="dialog"
            aria-label="Уведомления"
            className="fixed sm:absolute left-4 right-4 sm:left-auto sm:right-0 top-18 sm:top-full sm:mt-2 z-50 sm:w-96 max-h-[75vh] flex flex-col bg-[#151619] border border-[#222428] rounded-2xl shadow-2xl overflow-hidden"
          >
            <div className="flex items-center justify-between px-4 py-3 border-b border-zinc-800/80 bg-[#1a1b1f]">
              <span className="text-sm font-semibold text-zinc-100">Уведомления</span>
              <button
                type="button"
                onClick={toggle}
                className="text-zinc-400 hover:text-white text-xs px-1.5 py-0.5"
              >
                ✕
              </button>
            </div>

            <div className="p-3 overflow-y-auto flex-1 flex flex-col gap-2">
              {(error || list.error) && (
                <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-3 py-2 rounded-lg text-xs">
                  {error || list.error}
                </p>
              )}

              {list.data?.length === 0 && (
                <p className="py-8 text-center text-zinc-500 text-xs">Уведомлений нет</p>
              )}

              <ul className="flex flex-col gap-2">
                {list.data?.map((n) => (
                  <li
                    key={n.id}
                    data-unread={!n.has_read}
                    className={`p-3 rounded-xl border text-xs flex flex-col gap-1.5 transition ${
                      !n.has_read
                        ? 'bg-zinc-800/70 border-zinc-700 border-l-4 border-l-amber-500'
                        : 'bg-[#0e0f11] border-zinc-800/80 text-zinc-300'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <div className="leading-relaxed text-zinc-200">
                        {!n.has_read && (
                          <span className="inline-block mr-1.5 text-[10px] font-bold uppercase tracking-wider text-amber-400">
                            Новое
                          </span>
                        )}
                        {n.title && <strong className="font-semibold text-white">{n.title}: </strong>}
                        <span>{n.text}</span>
                      </div>

                      <button
                        type="button"
                        onClick={() => run(() => notificationApi.remove(n.id))}
                        aria-label="Удалить уведомление"
                        className="text-zinc-500 hover:text-red-400 px-1 shrink-0 transition"
                      >
                        ✕
                      </button>
                    </div>

                    <small className="text-[11px] font-mono text-zinc-500">{formatDate(n.date)}</small>
                  </li>
                ))}
              </ul>
            </div>

            {!!list.data?.length && (
              <div className="p-2.5 border-t border-zinc-800/80 bg-[#1a1b1f]">
                <button
                  type="button"
                  onClick={() => run(notificationApi.removeAll)}
                  className="w-full py-1.5 px-3 rounded-lg bg-red-950/40 hover:bg-red-900/60 border border-red-800/50 text-red-300 text-xs font-medium transition"
                >
                  Удалить все
                </button>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  )
}
