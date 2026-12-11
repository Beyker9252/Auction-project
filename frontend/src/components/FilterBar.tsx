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

  return (
    <div>
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}>
        фильтры
      </button>
      <input
        type="search"
        placeholder="Поиск по названию"
        value={filters.search}
        onChange={(e) => onChange({ ...filters, search: e.target.value })}
      />

      {open && (
        <div role="dialog" aria-label="Фильтры">
          {options.error && <p role="alert">{options.error}</p>}

          <fieldset>
            <legend>редкость</legend>
            {options.data?.rarities.map((rarity) => (
              <label key={rarity.id}>
                <input
                  type="checkbox"
                  checked={filters.rarityIds.includes(rarity.id)}
                  onChange={(e) =>
                    onChange({ ...filters, rarityIds: toggle(filters.rarityIds, [rarity.id], e.target.checked) })
                  }
                />
                {rarity.name}
              </label>
            ))}
          </fieldset>

          <fieldset>
            <legend>тип</legend>
            {options.data?.groups.map((group) => {
              const ids = group.item_class.map((c) => c.id)
              const checked = ids.filter((id) => filters.classIds.includes(id)).length
              const setClasses = (changed: number[], on: boolean) =>
                onChange({ ...filters, classIds: toggle(filters.classIds, changed, on) })
              return (
                <div key={group.id}>
                  <label>
                    <input
                      type="checkbox"
                      checked={checked === ids.length}
                      ref={(el) => {
                        if (el) el.indeterminate = checked > 0 && checked < ids.length
                      }}
                      onChange={(e) => setClasses(ids, e.target.checked)}
                    />
                    <strong>{group.name}</strong>
                  </label>
                  <ul>
                    {group.item_class.map((itemClass) => (
                      <li key={itemClass.id}>
                        <label>
                          <input
                            type="checkbox"
                            checked={filters.classIds.includes(itemClass.id)}
                            onChange={(e) => setClasses([itemClass.id], e.target.checked)}
                          />
                          {itemClass.name}
                        </label>
                      </li>
                    ))}
                  </ul>
                </div>
              )
            })}
          </fieldset>

          <button type="button" onClick={() => onChange({ ...filters, rarityIds: [], classIds: [] })}>
            Сбросить
          </button>
        </div>
      )}
    </div>
  )
}
