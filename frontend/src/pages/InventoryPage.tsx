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

  if (owner.error) {
    return (
      <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
        {owner.error}
      </p>
    )
  }

  return (
    <>
      <section aria-label="Инвентарь" className="flex flex-col gap-6">
        <div className="flex flex-col gap-4">
          <h1 className="m-0">
            Инвентарь:{' '}
            <Link to={`/profile/${userId}`} className="text-amber-400 hover:text-amber-300 transition">
              {owner.data?.username ?? userId}
            </Link>
          </h1>

          {message && (
            <p
              role="status"
              className="bg-emerald-950/50 border border-emerald-800/60 text-emerald-300 px-4 py-3 rounded-xl text-sm"
            >
              {message}
            </p>
          )}
        </div>

        {/* Блок действующих лотов пользователя */}
        <div className="flex flex-col gap-3">
          <h2 className="m-0 text-lg font-semibold text-zinc-200">Действующие лоты</h2>
          {lots.error && (
            <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
              {lots.error}
            </p>
          )}
          {lots.data && (
            <LotList
              lots={lots.data}
              selectedId={selectedLot?.id ?? null}
              onSelect={(lotId) => select({ lotId })}
            />
          )}
        </div>

        {/* Блок предметов в инвентаре */}
        <div className="flex flex-col gap-4 pt-4 border-t border-zinc-800/80">
          <h2 className="m-0 text-lg font-semibold text-zinc-200">Предметы</h2>

          <div className="bg-[#151619] border border-[#222428] rounded-xl p-4 flex flex-col gap-3">
            <FilterBar filters={filters} onChange={setFilters} />
            <div className="border-t border-zinc-800/80 pt-3">
              <SortBar sort={sort} keys={['name', 'rarity', 'item_class']} onChange={setSort} />
            </div>
          </div>

          {slots.error && (
            <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
              {slots.error}
            </p>
          )}

          {slots.data && visible.length === 0 && (
            <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
              Предметов нет
            </div>
          )}

          <ul className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {visible.map((slot, index) => (
              <ItemRow
                key={`${slot.id}-${index}`}
                item={slot.item}
                selected={selectedSlot?.index === index}
                onSelect={() => select({ index, slotId: slot.id })}
              />
            ))}
          </ul>
        </div>
      </section>

      {selectedLot && (
        <aside className="lg:sticky lg:top-22 h-fit bg-[#151619] border border-[#222428] rounded-xl p-5 shadow-xl">
          <LotDetails key={selectedLot.id} lot={selectedLot} onDone={done} />
        </aside>
      )}

      {selectedSlot && (
        <aside className="lg:sticky lg:top-22 h-fit bg-[#151619] border border-[#222428] rounded-xl p-5 shadow-xl">
          {detail.error && (
            <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
              {detail.error}
            </p>
          )}
          {detail.data && (
            <ItemDetails item={detail.data.item}>
              {isOwn && (
                <div
                  key={`${selectedSlot.index}-${selectedSlot.slotId}`}
                  className="mt-4 pt-4 border-t border-zinc-800 flex flex-col gap-3"
                >
                  {detail.data.is_transferable ? (
                    <CreateLotForm slotId={selectedSlot.slotId} onDone={done} />
                  ) : (
                    <p className="text-xs text-zinc-500 bg-[#0e0f11] border border-zinc-800/80 rounded-lg px-3 py-2 text-center">
                      Этот предмет нельзя выставить на аукцион
                    </p>
                  )}

                  <div className="flex items-center gap-2">
                    {detail.data.item.is_usable && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => run(() => inventoryApi.use(selectedSlot.slotId))}
                        className="flex-1 py-2 px-3 rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold text-sm transition"
                      >
                        Использовать
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => {
                        if (window.confirm('Выбросить предмет безвозвратно?')) {
                          void run(() => inventoryApi.drop(selectedSlot.slotId))
                        }
                      }}
                      className={`${
                        detail.data.item.is_usable ? 'px-3' : 'w-full'
                      } py-2 rounded-lg bg-red-950/60 hover:bg-red-900/80 border border-red-800/70 text-red-300 text-sm font-medium transition`}
                    >
                      Выбросить
                    </button>
                  </div>
                </div>
              )}
            </ItemDetails>
          )}
        </aside>
      )}
    </>
  )
}
