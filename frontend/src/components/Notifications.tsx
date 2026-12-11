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
      //При закрытии все уведомления считаются прочитанными
      await run(notificationApi.readAll)
    } else {
      setOpen(true)
    }
  }

  return (
    <div>
      <button
        type="button"
        onClick={toggle}
        aria-expanded={open}
        aria-label="Уведомления"
        className="inline-flex items-center gap-1"
      >
        <img src="/notification.jpeg" alt="" className="w-6 h-6 object-contain" />
        {unread.data ? <span>{unread.data}</span> : null}
      </button>
      {open && (
        <div role="dialog" aria-label="Уведомления">
          {(error || list.error) && <p role="alert">{error || list.error}</p>}
          {list.data?.length === 0 && <p>Уведомлений нет</p>}
          <ul>
            {list.data?.map((n) => (
              <li key={n.id} data-unread={!n.has_read}>
                {!n.has_read && <span>(новое) </span>}
                {n.title && <strong>{n.title} </strong>}
                {n.text} <small>{formatDate(n.date)}</small>{' '}
                <button type="button" onClick={() => run(() => notificationApi.remove(n.id))}>
                  Удалить
                </button>
              </li>
            ))}
          </ul>
          {!!list.data?.length && (
            <button type="button" onClick={() => run(notificationApi.removeAll)}>
              Удалить все
            </button>
          )}
        </div>
      )}
    </div>
  )
}
