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
      <section aria-label="Справочник">
        <FilterBar filters={filters} onChange={setFilters} />
        <SortBar sort={sort} keys={['name', 'rarity', 'item_class']} onChange={setSort} />
        {me?.is_admin && <Link to="/catalog/add">Добавить предмет, редкости и типы</Link>}
        {message && <p role="status">{message}</p>}
        {items.error && <p role="alert">{items.error}</p>}
        {!items.data && !items.error && <p>Загрузка…</p>}
        {items.data && visible.length === 0 && <p>Предметов нет</p>}
        <ul>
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
        <aside>
          {detail.error && <p role="alert">{detail.error}</p>}
          {detail.data && (
            <ItemDetails item={detail.data}>
              {me?.is_admin && (
                <p>
                  <Link to={`/catalog/edit/${selected.id}`}>Редактировать</Link>{' '}
                  <button type="button" onClick={() => remove(selected.id)}>
                    Удалить
                  </button>
                </p>
              )}
            </ItemDetails>
          )}
        </aside>
      )}
    </>
  )
}
