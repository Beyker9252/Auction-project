import { useState } from 'react'
import { lotApi, type SortOrder } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import FilterBar from '../components/FilterBar.tsx'
import LotDetails from '../components/LotDetails.tsx'
import LotList from '../components/LotList.tsx'
import SortBar, { defaultSort } from '../components/SortBar.tsx'
import { useFilters } from '../hooks/useFilters.ts'
import { useLoad } from '../hooks/useLoad.ts'

export default function HomePage() {
  const { refresh } = useAuth()
  const { filters, setFilters, server, serverKey } = useFilters()
  const [sort, setSort] = useState(defaultSort)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [message, setMessage] = useState('')

  const sortBy = (sort.key === 'item_class' || sort.key === 'rarity') ? undefined : sort.key
  const sortOrder: SortOrder = sort.asc[sort.key] ? 'asc' : 'desc'

  const lots = useLoad(
    `lots-${serverKey}-${sortBy}-${sortOrder}`,
    () => lotApi.list({ ...server, sort_by: sortBy, sort_order: sortOrder }),
    5000,
  )

  const visible = lots.data ?? []
  const selected = visible.find((lot) => lot.id === selectedId)

  function done(text: string) {
    setMessage(text)
    void lots.reload()
    void refresh()
  }

  function select(id: number) {
    setMessage('')
    setSelectedId(id)
  }

  return (
    <>
      <section aria-label="Лоты" className="flex flex-col gap-4">
        <div className="bg-[#151619] border border-[#222428] rounded-xl p-4 flex flex-col gap-3">
          <FilterBar filters={filters} onChange={setFilters} />
          <div className="border-t border-zinc-800/80 pt-3">
            <SortBar sort={sort} onChange={setSort} />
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

        {lots.error && (
          <p
            role="alert"
            className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm"
          >
            {lots.error}
          </p>
        )}

        {!lots.data && !lots.error && (
          <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
            Загрузка лотов…
          </div>
        )}

        {lots.data && <LotList lots={visible} selectedId={selectedId} onSelect={select} />}
      </section>

      {selected && (
        <aside className="lg:sticky lg:top-22 h-fit bg-[#151619] border border-[#222428] rounded-xl p-5 shadow-xl">
          <LotDetails key={selected.id} lot={selected} onDone={done} />
        </aside>
      )}
    </>
  )
}
