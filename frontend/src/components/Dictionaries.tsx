import { useState } from 'react'
import { dictionaryApi } from '../api/endpoints.ts'
import type { Group, ItemClass, RarityFull } from '../types.ts'
import { errorMessage } from '../utils/format.ts'

export interface DictionaryData {
  rarities: RarityFull[]
  groups: Group[]
  classes: ItemClass[]
}

type Run = (action: () => Promise<unknown>) => Promise<void>

// Редактирование таблиц редкостей, групп типов и типов
export default function Dictionaries({ data, onChanged }: { data: DictionaryData; onChanged: () => Promise<void> }) {
  const [error, setError] = useState('')

  const run: Run = async (action) => {
    setError('')
    try {
      await action()
      await onChanged()
    } catch (e) {
      setError(errorMessage(e))
    }
  }

  const remove = (action: () => Promise<unknown>) => {
    if (window.confirm('Удалить запись?')) void run(action)
  }

  return (
    <section aria-label="Таблицы" className="flex flex-col gap-6">
      {error && (
        <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-3 py-2 rounded-lg text-xs">
          {error}
        </p>
      )}

      {/* Секция редкостей */}
      <div className="flex flex-col gap-2.5">
        <div>
          <h2 className="m-0 text-base font-semibold text-zinc-200">Редкости</h2>
          <p className="text-xs text-zinc-500 mt-0.5">Вес — доля вероятности выпадения из кейса. 0 — не выпадает</p>
        </div>

        <div className="flex flex-col gap-2">
          {data.rarities.map((rarity) => (
            <RarityRow
              key={rarity.id}
              initial={rarity}
              onSave={(value) => run(() => dictionaryApi.updateRarity(rarity.id, value))}
              onRemove={() => remove(() => dictionaryApi.removeRarity(rarity.id))}
            />
          ))}
          <RarityRow
            key={`new-rarity-${data.rarities.length}`}
            initial={{ name: '', color: '#d3d3d3', weight: 1 }}
            onSave={(value) => run(() => dictionaryApi.createRarity(value))}
          />
        </div>
      </div>

      {/* Секция групп типов */}
      <div className="flex flex-col gap-2.5 pt-5 border-t border-zinc-800/80">
        <h2 className="m-0 text-base font-semibold text-zinc-200">Группы типов</h2>

        <div className="flex flex-col gap-2">
          {data.groups.map((group) => (
            <GroupRow
              key={group.id}
              initial={group.name}
              onSave={(name) => run(() => dictionaryApi.updateGroup(group.id, name))}
              onRemove={() => {
                if (data.classes.some((c) => c.group_id === group.id)) {
                  setError('Сначала перенесите или удалите типы этой группы')
                } else {
                  remove(() => dictionaryApi.removeGroup(group.id))
                }
              }}
            />
          ))}
          <GroupRow
            key={`new-group-${data.groups.length}`}
            initial=""
            onSave={(name) => run(() => dictionaryApi.createGroup(name))}
          />
        </div>
      </div>

      {/* Секция типов */}
      <div className="flex flex-col gap-2.5 pt-5 border-t border-zinc-800/80">
        <h2 className="m-0 text-base font-semibold text-zinc-200">Типы</h2>

        <div className="flex flex-col gap-2">
          {data.classes.map((itemClass) => (
            <ClassRow
              key={itemClass.id}
              groups={data.groups}
              initial={itemClass}
              onSave={(value) => run(() => dictionaryApi.updateClass(itemClass.id, value))}
              onRemove={() => remove(() => dictionaryApi.removeClass(itemClass.id))}
            />
          ))}
          <ClassRow
            key={`new-class-${data.classes.length}`}
            groups={data.groups}
            initial={{ name: '', group_id: null }}
            onSave={(value) => run(() => dictionaryApi.createClass(value))}
          />
        </div>
      </div>
    </section>
  )
}

function Buttons({ valid, onSave, onRemove }: { valid: boolean; onSave: () => void; onRemove?: () => void }) {
  return (
    <div className="flex items-center gap-1.5 shrink-0">
      <button
        type="button"
        disabled={!valid}
        onClick={onSave}
        className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold transition ${
          onRemove
            ? 'bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-200'
            : 'bg-amber-500 hover:bg-amber-400 text-zinc-950'
        }`}
      >
        {onRemove ? 'Сохранить' : 'Добавить'}
      </button>
      {onRemove && (
        <button
          type="button"
          onClick={onRemove}
          className="px-2.5 py-1.5 rounded-lg bg-red-950/50 hover:bg-red-900/70 border border-red-800/60 text-red-300 text-xs font-medium transition"
        >
          Удалить
        </button>
      )}
    </div>
  )
}

function RarityRow({
  initial,
  onSave,
  onRemove,
}: {
  initial: Omit<RarityFull, 'id'>
  onSave: (value: Omit<RarityFull, 'id'>) => void
  onRemove?: () => void
}) {
  const [name, setName] = useState(initial.name)
  const [color, setColor] = useState(initial.color)
  const [weight, setWeight] = useState(String(initial.weight))
  const number = Number(weight)
  const valid = name.trim() !== '' && weight !== '' && Number.isInteger(number) && number >= 0

  return (
    <div className="flex flex-wrap sm:flex-nowrap items-center gap-1.5 bg-[#0e0f11] border border-zinc-800/80 p-2 rounded-xl">
      <input
        aria-label="Название редкости"
        placeholder="Название"
        maxLength={50}
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="flex-1 min-w-0 py-1.5 px-2.5 text-xs"
      />
      <input
        aria-label="Цвет"
        type="color"
        value={color}
        onChange={(e) => setColor(e.target.value)}
        className="w-8 h-8 p-0.5 rounded-lg bg-[#151619] border border-zinc-700 cursor-pointer shrink-0"
      />
      <input
        aria-label="Вес"
        type="number"
        min={0}
        step={1}
        value={weight}
        onChange={(e) => setWeight(e.target.value)}
        className="w-16 py-1.5 px-2 text-xs font-mono shrink-0"
      />
      <Buttons valid={valid} onSave={() => onSave({ name, color, weight: number })} onRemove={onRemove} />
    </div>
  )
}

function GroupRow({ initial, onSave, onRemove }: { initial: string; onSave: (name: string) => void; onRemove?: () => void }) {
  const [name, setName] = useState(initial)
  return (
    <div className="flex flex-wrap sm:flex-nowrap items-center gap-1.5 bg-[#0e0f11] border border-zinc-800/80 p-2 rounded-xl">
      <input
        aria-label="Название группы"
        placeholder="Название группы"
        maxLength={50}
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="flex-1 min-w-0 py-1.5 px-2.5 text-xs"
      />
      <Buttons valid={name.trim() !== ''} onSave={() => onSave(name)} onRemove={onRemove} />
    </div>
  )
}

function ClassRow({
  groups,
  initial,
  onSave,
  onRemove,
}: {
  groups: Group[]
  initial: { name: string; group_id: number | null }
  onSave: (value: { name: string; group_id: number }) => void
  onRemove?: () => void
}) {
  const [name, setName] = useState(initial.name)
  const [groupId, setGroupId] = useState(initial.group_id ?? 0)
  return (
    <div className="flex flex-wrap sm:flex-nowrap items-center gap-1.5 bg-[#0e0f11] border border-zinc-800/80 p-2 rounded-xl">
      <input
        aria-label="Название типа"
        placeholder="Название типа"
        maxLength={50}
        value={name}
        onChange={(e) => setName(e.target.value)}
        className="flex-1 min-w-0 py-1.5 px-2.5 text-xs"
      />
      <select
        aria-label="Группа"
        value={groupId}
        onChange={(e) => setGroupId(Number(e.target.value))}
        className="w-28 sm:w-32 py-1.5 px-2 text-xs shrink-0"
      >
        <option value={0} disabled>
          группа…
        </option>
        {groups.map((group) => (
          <option key={group.id} value={group.id}>
            {group.name}
          </option>
        ))}
      </select>
      <Buttons valid={name.trim() !== '' && groupId > 0} onSave={() => onSave({ name, group_id: groupId })} onRemove={onRemove} />
    </div>
  )
}
