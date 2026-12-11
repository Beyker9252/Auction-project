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

  const sortBy = sort.key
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
      <section aria-label="Лоты">
        <FilterBar filters={filters} onChange={setFilters} />
        <SortBar sort={sort} onChange={setSort} />
        {message && <p role="status">{message}</p>}
        {lots.error && <p role="alert">{lots.error}</p>}
        {!lots.data && !lots.error && <p>Загрузка…</p>}
        {lots.data && <LotList lots={visible} selectedId={selectedId} onSelect={select} />}
      </section>
      {selected && (
        <aside>
          <LotDetails key={selected.id} lot={selected} onDone={done} />
        </aside>
      )}
    </>
  )
}
