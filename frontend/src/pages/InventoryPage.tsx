import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { inventoryApi, lotApi, userApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import CreateLotForm from '../components/CreateLotForm.tsx'
import FilterBar from '../components/FilterBar.tsx'
import ItemDetails from '../components/ItemDetails.tsx'
import ItemRow from '../components/ItemRow.tsx'
import LotDetails from '../components/LotDetails.tsx'
import LotList from '../components/LotList.tsx'
import SortBar, { defaultSort } from '../components/SortBar.tsx'
import { useFilters } from '../hooks/useFilters.ts'
import { useLoad } from '../hooks/useLoad.ts'
import type { InventorySlot } from '../types.ts'
import { compareNames, errorMessage, matchesSearch } from '../utils/format.ts'

// Что открыто в правой панели: лот или ячейка инвентаря
type Selection = { lotId: number } | { index: number; slotId: number } | null

export default function InventoryPage() {
  const { userId = '' } = useParams()
  const { me, refresh } = useAuth()
  const isOwn = me?.id === userId
  const { filters, setFilters } = useFilters()
  const [sort, setSort] = useState(defaultSort)
  const [selection, setSelection] = useState<Selection>(null)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const owner = useLoad(`user-${userId}`, () => userApi.detail(userId))
  const lots = useLoad(`user-lots-${userId}`, () => lotApi.byUser(userId), 5000)
  const slots = useLoad(`inventory-${userId}`, () => inventoryApi.byUser(userId), 5000)

  const slotId = selection && 'slotId' in selection ? selection.slotId : null
  const detail = useLoad(slotId === null ? null : `slot-${slotId}`, () => inventoryApi.slot(slotId!))

  const direction = sort.asc[sort.key] ? 1 : -1

  function compareSlots(a: InventorySlot, b: InventorySlot): number {
    switch (sort.key) {
      case 'rarity':
        return (
          direction * (a.item.rarity.id - b.item.rarity.id) ||
          direction * (a.item.item_class_id - b.item.item_class_id) ||
          direction * compareNames(a.item.name, b.item.name) ||
          a.id - b.id
        )
      case 'item_class':
        return (
          direction * (a.item.item_class_id - b.item.item_class_id) ||
          direction * (a.item.rarity.id - b.item.rarity.id) ||
          direction * compareNames(a.item.name, b.item.name) ||
          a.id - b.id
        )
      default:
        return direction * compareNames(a.item.name, b.item.name) || a.id - b.id
    }
  }

  const visible = (slots.data ?? [])
    .filter(
      (slot) =>
        matchesSearch(slot.item.name, filters.search) &&
        (filters.rarityIds.length === 0 || filters.rarityIds.includes(slot.item.rarity.id)) &&
        (filters.classIds.length === 0 || filters.classIds.includes(slot.item.item_class_id)),
    )
    .sort(compareSlots)

  const selectedLot = selection && 'lotId' in selection ? lots.data?.find((l) => l.id === selection.lotId) : undefined
  const selectedSlot =
    selection && 'index' in selection && visible[selection.index]?.id === selection.slotId ? selection : null

  function done(text: string) {
    setMessage(text)
    setSelection(null) // состав инвентаря изменился
    void slots.reload()
    void lots.reload()
    void refresh()
  }

  function select(next: Selection) {
    setMessage('')
    setSelection(next)
  }

  async function run(action: () => Promise<{ detail: string }>) {
    setBusy(true)
    try {
      done((await action()).detail)
    } catch (e) {
      setMessage(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  if (owner.error) return <p role="alert">{owner.error}</p>

  return (
    <>
      <section aria-label="Инвентарь">
        <h1>
          Инвентарь: <Link to={`/profile/${userId}`}>{owner.data?.username ?? userId}</Link>
        </h1>
        {message && <p role="status">{message}</p>}

        <h2>Действующие лоты</h2>
        {lots.error && <p role="alert">{lots.error}</p>}
        {lots.data && <LotList lots={lots.data} selectedId={selectedLot?.id ?? null} onSelect={(lotId) => select({ lotId })} />}

        <h2>Предметы</h2>
        <FilterBar filters={filters} onChange={setFilters} />
        <SortBar sort={sort} keys={['name', 'rarity', 'item_class']} onChange={setSort} />
        {slots.error && <p role="alert">{slots.error}</p>}
        {slots.data && visible.length === 0 && <p>Предметов нет</p>}
        <ul>
          {visible.map((slot, index) => (
            //один предмет - одна ячейка
            //id слота у одинаковых предметов повторяется
            <ItemRow
              key={`${slot.id}-${index}`}
              item={slot.item}
              selected={selectedSlot?.index === index}
              onSelect={() => select({ index, slotId: slot.id })}
            />
          ))}
        </ul>
      </section>

      {selectedLot && (
        <aside>
          <LotDetails key={selectedLot.id} lot={selectedLot} onDone={done} />
        </aside>
      )}

      {selectedSlot && (
        <aside>
          {detail.error && <p role="alert">{detail.error}</p>}
          {detail.data && (
            <ItemDetails item={detail.data.item}>
              {isOwn && (
                <div key={`${selectedSlot.index}-${selectedSlot.slotId}`}>
                  {detail.data.is_transferable ? (
                    <CreateLotForm slotId={selectedSlot.slotId} onDone={done} />
                  ) : (
                    <p>Этот предмет нельзя выставить на аукцион</p>
                  )}
                  {detail.data.item.is_usable && (
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => run(() => inventoryApi.use(selectedSlot.slotId))}
                    >
                      Использовать
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => {
                      if (window.confirm('Выбросить предмет безвозвратно?')) void run(() => inventoryApi.drop(selectedSlot.slotId))
                    }}
                  >
                    Выбросить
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
