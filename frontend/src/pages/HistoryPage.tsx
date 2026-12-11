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

  if (loading) {
    return (
      <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
        Загрузка…
      </div>
    )
  }

  if (owner.error) {
    return (
      <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
        {owner.error}
      </p>
    )
  }

  return (
    <>
      <section aria-label="История сделок" className="flex flex-col gap-4">
        <h1 className="m-0">
          История сделок:{' '}
          <Link to={`/profile/${userId}`} className="text-amber-400 hover:text-amber-300 transition">
            {owner.data?.username ?? userId}
          </Link>
        </h1>

        {!allowed && (
          <div className="bg-[#151619] border border-[#222428] rounded-xl p-6 text-zinc-400 text-sm">
            Чужую историю сделок сервер отдаёт только администратору.
          </div>
        )}

        {history.error && (
          <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
            {history.error}
          </p>
        )}

        {deals?.length === 0 && (
          <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
            Сделок за последние 30 дней нет
          </div>
        )}

        <ul className="flex flex-col gap-2">
          {deals?.map((row) => {
            const isSelected = row.id === selectedId
            return (
              <li key={row.id}>
                <button
                  type="button"
                  aria-pressed={isSelected}
                  onClick={() => setSelectedId(row.id)}
                  className={`w-full text-left px-4 py-3 rounded-xl border transition flex flex-wrap items-center justify-between gap-3 ${
                    isSelected
                      ? 'bg-zinc-800/90 border-amber-500/80 text-zinc-100 ring-1 ring-amber-500/40'
                      : 'bg-[#151619] border-[#222428] hover:border-zinc-700 text-zinc-200'
                  }`}
                >
                  <div className="flex items-center gap-3 min-w-0">
                    <time className="text-xs font-mono text-zinc-500 shrink-0">{formatDate(row.date)}</time>
                    <span className="font-medium truncate">{row.item.name}</span>
                    <span className="text-xs shrink-0">
                      <RarityName rarity={row.item.rarity} />
                    </span>
                  </div>
                  <span className="font-mono font-semibold text-sm text-amber-400 shrink-0">
                    {formatMoney(row.amount)}
                  </span>
                </button>
              </li>
            )
          })}
        </ul>
      </section>

      {selectedId !== null && (
        <aside className="lg:sticky lg:top-22 h-fit bg-[#151619] border border-[#222428] rounded-xl p-5 shadow-xl">
          {detail.error && (
            <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
              {detail.error}
            </p>
          )}
          {detail.data && (
            <ItemDetails item={detail.data.item}>
              <div className="mt-4 pt-4 border-t border-zinc-800 flex flex-col gap-2 text-sm text-zinc-300">
                <div className="flex justify-between">
                  <span className="text-zinc-500">Продавец:</span>
                  {detail.data.seller ? (
                    <Link
                      to={`/profile/${detail.data.seller.id}`}
                      className="text-zinc-200 hover:text-amber-400 font-medium transition"
                    >
                      {detail.data.seller.username}
                    </Link>
                  ) : (
                    <span className="text-zinc-500">—</span>
                  )}
                </div>

                <div className="flex justify-between">
                  <span className="text-zinc-500">Покупатель:</span>
                  {detail.data.buyer ? (
                    <Link
                      to={`/profile/${detail.data.buyer.id}`}
                      className="text-zinc-200 hover:text-amber-400 font-medium transition"
                    >
                      {detail.data.buyer.username}
                    </Link>
                  ) : (
                    <span className="text-zinc-500">—</span>
                  )}
                </div>

                <div className="flex justify-between pt-2 border-t border-zinc-800/60">
                  <span className="text-zinc-500">Сумма сделки:</span>
                  <span className="font-mono font-semibold text-amber-400">
                    {formatMoney(detail.data.amount)}
                  </span>
                </div>
              </div>
            </ItemDetails>
          )}
        </aside>
      )}
    </>
  )
}
