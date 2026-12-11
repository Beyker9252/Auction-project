import { useState } from 'react'
import { Link } from 'react-router'
import { itemApi, type ItemSortBy, type SortOrder } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import FilterBar from '../components/FilterBar.tsx'
import ItemDetails from '../components/ItemDetails.tsx'
import ItemRow from '../components/ItemRow.tsx'
import SortBar, { defaultSort } from '../components/SortBar.tsx'
import { useFilters } from '../hooks/useFilters.ts'
import { useLoad } from '../hooks/useLoad.ts'
import { errorMessage } from '../utils/format.ts'

export default function CatalogPage() {
  const { me } = useAuth()
  const { filters, setFilters, server, serverKey } = useFilters()
  const [sort, setSort] = useState(defaultSort)
  const [selectedId, setSelectedId] = useState<string | null>(null)
  const [message, setMessage] = useState('')

  const sortBy = sort.key as ItemSortBy
  const sortOrder: SortOrder = sort.asc[sort.key] ? 'asc' : 'desc'

  const items = useLoad(
    `catalog-${serverKey}-${sortBy}-${sortOrder}`,
    () => itemApi.list({ ...server, sort_by: sortBy, sort_order: sortOrder }),
  )
  const detail = useLoad(selectedId && `item-${selectedId}`, () => itemApi.detail(selectedId!))

  const visible = items.data ?? []
  const selected = visible.find((item) => item.id === selectedId)

  function select(id: string) {
    setMessage('')
    setSelectedId(id)
  }

  async function remove(id: string) {
    if (!window.confirm('Удалить предмет из справочника?')) return
    try {
      await itemApi.remove(id)
      setSelectedId(null)
      setMessage('Предмет удалён')
      await items.reload()
    } catch (e) {
      setMessage(errorMessage(e))
    }
  }

  return (
    <>
      <section aria-label="Справочник" className="flex flex-col gap-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="m-0">Справочник предметов</h1>
          {me?.is_admin && (
            <Link
              to="/catalog/add"
              className="px-4 py-2 rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold text-sm transition"
            >
              + Добавить предмет, редкости и типы
            </Link>
          )}
        </div>

        <div className="bg-[#151619] border border-[#222428] rounded-xl p-4 flex flex-col gap-3">
          <FilterBar filters={filters} onChange={setFilters} />
          <div className="border-t border-zinc-800/80 pt-3">
            <SortBar sort={sort} keys={['name', 'rarity', 'item_class']} onChange={setSort} />
          </div>
        </div>

        {message && (
          <p
            role="status"
            className="bg-emerald-950/50 border border-emerald-800/60 text-emerald-300 px-4 py-3 rounded-xl text-sm"
          >
            {message}
          </p>
        )}

        {items.error && (
          <p
            role="alert"
            className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm"
          >
            {items.error}
          </p>
        )}

        {!items.data && !items.error && (
          <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
            Загрузка справочника…
          </div>
        )}

        {items.data && visible.length === 0 && (
          <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
            Предметов нет
          </div>
        )}

        <ul className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {visible.map((item) => (
            <ItemRow
              key={item.id}
              item={item}
              selected={item.id === selectedId}
              onSelect={() => select(item.id)}
            />
          ))}
        </ul>
      </section>

      {selected && (
        <aside className="lg:sticky lg:top-22 h-fit bg-[#151619] border border-[#222428] rounded-xl p-5 shadow-xl">
          {detail.error && (
            <p
              role="alert"
              className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm"
            >
              {detail.error}
            </p>
          )}
          {detail.data && (
            <ItemDetails item={detail.data}>
              {me?.is_admin && (
                <div className="flex items-center gap-3 pt-4 mt-4 border-t border-zinc-800">
                  <Link
                    to={`/catalog/edit/${selected.id}`}
                    className="flex-1 text-center py-2 px-3 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-200 text-sm font-medium transition"
                  >
                    Редактировать
                  </Link>
                  <button
                    type="button"
                    onClick={() => remove(selected.id)}
                    className="py-2 px-3 rounded-lg bg-red-950/60 hover:bg-red-900/80 border border-red-800/70 text-red-300 text-sm font-medium transition"
                  >
                    Удалить
                  </button>
                </div>
              )}
            </ItemDetails>
          )}
        </aside>
      )}
    </>
  )
}
