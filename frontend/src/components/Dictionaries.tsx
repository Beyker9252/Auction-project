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
    <section aria-label="Таблицы">
      {error && <p role="alert">{error}</p>}

      <h2>Редкости</h2>
      <p>Вес - доля вероятности выпадения из кейса. 0 - не выпадает</p>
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

      <h2>Группы типов</h2>
      {data.groups.map((group) => (
        <GroupRow
          key={group.id}
          initial={group.name}
          onSave={(name) => run(() => dictionaryApi.updateGroup(group.id, name))}
          onRemove={() => {
            if (data.classes.some((c) => c.group_id === group.id)) setError('Сначала перенесите или удалите типы этой группы')
            else remove(() => dictionaryApi.removeGroup(group.id))
          }}
        />
      ))}
      <GroupRow key={`new-group-${data.groups.length}`} initial="" onSave={(name) => run(() => dictionaryApi.createGroup(name))} />

      <h2>Типы</h2>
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
    </section>
  )
}

function Buttons({ valid, onSave, onRemove }: { valid: boolean; onSave: () => void; onRemove?: () => void }) {
  return (
    <>
      <button type="button" disabled={!valid} onClick={onSave}>
        {onRemove ? 'Сохранить' : 'Добавить'}
      </button>
      {onRemove && (
        <button type="button" onClick={onRemove}>
          Удалить
        </button>
      )}
    </>
  )
}

function RarityRow({ initial, onSave, onRemove }: {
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
    <div>
      <input aria-label="Название редкости" placeholder="Название" maxLength={50} value={name} onChange={(e) => setName(e.target.value)} />
      <input aria-label="Цвет" type="color" value={color} onChange={(e) => setColor(e.target.value)} />
      <input aria-label="Вес" type="number" min={0} step={1} value={weight} onChange={(e) => setWeight(e.target.value)} />
      <Buttons valid={valid} onSave={() => onSave({ name, color, weight: number })} onRemove={onRemove} />
    </div>
  )
}

function GroupRow({ initial, onSave, onRemove }: { initial: string; onSave: (name: string) => void; onRemove?: () => void }) {
  const [name, setName] = useState(initial)
  return (
    <div>
      <input aria-label="Название группы" placeholder="Название группы" maxLength={50} value={name} onChange={(e) => setName(e.target.value)} />
      <Buttons valid={name.trim() !== ''} onSave={() => onSave(name)} onRemove={onRemove} />
    </div>
  )
}

function ClassRow({ groups, initial, onSave, onRemove }: {
  groups: Group[]
  initial: { name: string; group_id: number | null }
  onSave: (value: { name: string; group_id: number }) => void
  onRemove?: () => void
}) {
  const [name, setName] = useState(initial.name)
  const [groupId, setGroupId] = useState(initial.group_id ?? 0)
  return (
    <div>
      <input aria-label="Название типа" placeholder="Название типа" maxLength={50} value={name} onChange={(e) => setName(e.target.value)} />
      <select aria-label="Группа" value={groupId} onChange={(e) => setGroupId(Number(e.target.value))}>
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
