import { useState } from 'react'
import { dictionaryApi } from '../api/endpoints.ts'
import type { Filters } from '../hooks/useFilters.ts'
import { useLoad } from '../hooks/useLoad.ts'
import type { GroupWithClasses, Rarity } from '../types.ts'

interface Props {
  filters: Filters
  onChange: (filters: Filters) => void
}

async function loadOptions(): Promise<{ rarities: Rarity[]; groups: GroupWithClasses[] }> {
  const [rarities, groups] = await Promise.all([
    dictionaryApi.publicRarities(),
    dictionaryApi.groupsWithClasses(),
  ])
  return {
    rarities: [...rarities].sort((a, b) => a.id - b.id),
    groups: groups.filter((g) => g.item_class.length > 0),
  }
}

const toggle = (list: number[], ids: number[], on: boolean) =>
  on ? [...new Set([...list, ...ids])] : list.filter((id) => !ids.includes(id))

export default function FilterBar({ filters, onChange }: Props) {
  const [open, setOpen] = useState(false)
  const options = useLoad('filter-options', loadOptions)
  const activeCount = filters.rarityIds.length + filters.classIds.length

  return (
    <div className="flex items-center gap-2.5">
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className={`px-3.5 py-2 rounded-lg text-sm font-medium border transition flex items-center gap-2 shrink-0 capitalize ${
          activeCount > 0 || open
            ? 'bg-amber-500/15 border-amber-500/60 text-amber-400'
            : 'bg-[#0e0f11] hover:bg-zinc-800 border-zinc-800 text-zinc-200'
        }`}
      >
        <span>Фильтры</span>
        {activeCount > 0 && (
          <span className="bg-amber-500 text-zinc-950 text-xs font-bold px-1.5 py-0.2 rounded-full">
            {activeCount}
          </span>
        )}
      </button>

      <input
        type="search"
        placeholder="Поиск по названию…"
        value={filters.search}
        onChange={(e) => onChange({ ...filters, search: e.target.value })}
        className="flex-1 min-w-0 bg-[#0e0f11]"
      />

      {open && (
        <>
          {/* Затемнение фона */}
          <div className="fixed inset-0 z-40 bg-black/75 backdrop-blur-xs" onClick={() => setOpen(false)} />

          <div
            role="dialog"
            aria-label="Фильтры"
            className="fixed inset-0 z-50 m-auto max-w-lg w-[calc(100%-2rem)] h-fit max-h-[85vh] overflow-y-auto bg-[#151619] border border-[#222428] rounded-2xl p-6 shadow-2xl flex flex-col gap-5"
          >
            <div className="flex items-center justify-between border-b border-zinc-800 pb-3">
              <h2 className="m-0 text-base font-semibold text-zinc-100">Фильтры предметов</h2>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="text-zinc-400 hover:text-white px-2 py-1 text-sm"
              >
                ✕
              </button>
            </div>

            {options.error && (
              <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-3 py-2 rounded-lg text-xs">
                {options.error}
              </p>
            )}

            <fieldset className="flex flex-col gap-2">
              <legend className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1.5">
                Редкость
              </legend>
              <div className="grid grid-cols-2 gap-2">
                {options.data?.rarities.map((rarity) => (
                  <label
                    key={rarity.id}
                    className="flex items-center gap-2.5 bg-[#0e0f11] border border-zinc-800/80 hover:border-zinc-700 px-3 py-2 rounded-xl text-sm text-zinc-200 cursor-pointer transition"
                  >
                    <input
                      type="checkbox"
                      checked={filters.rarityIds.includes(rarity.id)}
                      onChange={(e) =>
                        onChange({ ...filters, rarityIds: toggle(filters.rarityIds, [rarity.id], e.target.checked) })
                      }
                      className="accent-amber-500 w-4 h-4 rounded cursor-pointer"
                    />
                    <span className="truncate">{rarity.name}</span>
                  </label>
                ))}
              </div>
            </fieldset>

            <fieldset className="flex flex-col gap-3">
              <legend className="text-xs font-semibold uppercase tracking-wider text-zinc-400 mb-1">
                Тип предмета
              </legend>
              <div className="flex flex-col gap-3">
                {options.data?.groups.map((group) => {
                  const ids = group.item_class.map((c) => c.id)
                  const checked = ids.filter((id) => filters.classIds.includes(id)).length
                  const setClasses = (changed: number[], on: boolean) =>
                    onChange({ ...filters, classIds: toggle(filters.classIds, changed, on) })
                  return (
                    <div key={group.id} className="bg-[#0e0f11] border border-zinc-800/80 rounded-xl p-3 flex flex-col gap-2">
                      <label className="flex items-center gap-2 text-sm text-zinc-100 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={checked === ids.length}
                          ref={(el) => {
                            if (el) el.indeterminate = checked > 0 && checked < ids.length
                          }}
                          onChange={(e) => setClasses(ids, e.target.checked)}
                          className="accent-amber-500 w-4 h-4 rounded cursor-pointer"
                        />
                        <strong className="font-semibold">{group.name}</strong>
                      </label>
                      <ul className="grid grid-cols-2 gap-1.5 pl-6">
                        {group.item_class.map((itemClass) => (
                          <li key={itemClass.id}>
                            <label className="flex items-center gap-2 text-xs text-zinc-300 hover:text-white cursor-pointer py-0.5">
                              <input
                                type="checkbox"
                                checked={filters.classIds.includes(itemClass.id)}
                                onChange={(e) => setClasses([itemClass.id], e.target.checked)}
                                className="accent-amber-500 w-3.5 h-3.5 rounded cursor-pointer"
                              />
                              <span className="truncate">{itemClass.name}</span>
                            </label>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )
                })}
              </div>
            </fieldset>

            <div className="flex items-center gap-2.5 pt-3 border-t border-zinc-800">
              <button
                type="button"
                onClick={() => onChange({ ...filters, rarityIds: [], classIds: [] })}
                className="flex-1 py-2 px-4 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-300 text-sm font-medium transition"
              >
                Сбросить
              </button>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="flex-1 py-2 px-4 rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold text-sm transition"
              >
                Применить
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  )
}

