import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { historyApi, userApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import ItemDetails from '../components/ItemDetails.tsx'
import RarityName from '../components/RarityName.tsx'
import { useLoad } from '../hooks/useLoad.ts'
import { formatDate, formatMoney } from '../utils/format.ts'

export default function HistoryPage() {
  const { userId = '' } = useParams()
  const { me, loading } = useAuth()
  const isOwn = me?.id === userId
  const allowed = isOwn || !!me?.is_admin
  const [selectedId, setSelectedId] = useState<number | null>(null)

  const owner = useLoad(`user-${userId}`, () => userApi.detail(userId))
  const history = useLoad(allowed ? `history-${userId}-${isOwn}` : null, () =>
    isOwn ? historyApi.mine() : historyApi.adminByUser(userId),
  )
  const detail = useLoad(selectedId === null ? null : `history-slot-${selectedId}`, () => historyApi.detail(selectedId!))

  // Сделки - записи с суммой. Подарки, открытие кейсов и выброс имеют сумму 0.
  const deals = history.data?.filter((row) => row.amount > 0)

  if (loading) return <p>Загрузка…</p>
  if (owner.error) return <p role="alert">{owner.error}</p>

  return (
    <>
      <section aria-label="История сделок">
        <h1>
          История сделок: <Link to={`/profile/${userId}`}>{owner.data?.username ?? userId}</Link>
        </h1>
        {!allowed && <p>Чужую историю сделок сервер отдаёт только администратору.</p>}
        {history.error && <p role="alert">{history.error}</p>}
        {deals?.length === 0 && <p>Сделок за последние 30 дней нет</p>}
        <ul>
          {deals?.map((row) => (
            <li key={row.id}>
              <button type="button" aria-pressed={row.id === selectedId} onClick={() => setSelectedId(row.id)}>
                <time>{formatDate(row.date)}</time> {row.item.name} <RarityName rarity={row.item.rarity} /> {formatMoney(row.amount)}
              </button>
            </li>
          ))}
        </ul>
      </section>
      {selectedId !== null && (
        <aside>
          {detail.error && <p role="alert">{detail.error}</p>}
          {detail.data && (
            <ItemDetails item={detail.data.item}>
              <p>
                Продавец: {detail.data.seller && <Link to={`/profile/${detail.data.seller.id}`}>{detail.data.seller.username}</Link>}
                <br />
                Покупатель: {detail.data.buyer && <Link to={`/profile/${detail.data.buyer.id}`}>{detail.data.buyer.username}</Link>}
                <br />
                Сумма сделки: {formatMoney(detail.data.amount)}
              </p>
            </ItemDetails>
          )}
        </aside>
      )}
    </>
  )
}
