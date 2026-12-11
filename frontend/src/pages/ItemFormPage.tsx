import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router'
import { assetUrl } from '../api/client.ts'
import { dictionaryApi, itemApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import Dictionaries, { type DictionaryData } from '../components/Dictionaries.tsx'
import { useLoad } from '../hooks/useLoad.ts'
import type { ItemRead, ItemType, Properties } from '../types.ts'
import { errorMessage, parsePrice } from '../utils/format.ts'

const itemTypes: Record<ItemType, string> = {
  regular: 'Обычный предмет',
  item_case: 'Кейс с предметом',
  currency_case: 'Кейс с валютой',
  currency_coupon: 'Купон',
}

async function loadDictionaries(): Promise<DictionaryData> {
  const [rarities, groups, classes] = await Promise.all([
    dictionaryApi.rarities(),
    dictionaryApi.groups(),
    dictionaryApi.classes(),
  ])
  return { rarities, groups, classes }
}

// Страница администратора: создание/редактирование предмета и таблиц
export default function ItemFormPage() {
  const { itemId } = useParams()
  const { me, loading } = useAuth()
  const isAdmin = !!me?.is_admin
  const [formNumber, setFormNumber] = useState(0)
  const dictionaries = useLoad(isAdmin ? 'dictionaries' : null, loadDictionaries)
  const item = useLoad(isAdmin && itemId ? `admin-item-${itemId}` : null, () => itemApi.adminGet(itemId!))

  if (loading) return <p>Загрузка…</p>
  if (!isAdmin) return <p>Редактировать справочник может только администратор.</p>
  const error = dictionaries.error ?? item.error
  if (error) return <p role="alert">{error}</p>
  if (!dictionaries.data || (itemId && !item.data)) return <p>Загрузка…</p>

  return (
    <>
      <Link to="/catalog">К справочнику</Link>
      <ItemForm key={formNumber} initial={item.data} data={dictionaries.data} />
      {!itemId && (
        <button type="button" onClick={() => setFormNumber(formNumber + 1)}>
          Очистить форму для следующего предмета
        </button>
      )}
      <Dictionaries data={dictionaries.data} onChanged={dictionaries.reload} />
    </>
  )
}

type Row = { key: number; name: string; value: string }

function ItemForm({ initial, data }: { initial?: ItemRead; data: DictionaryData }) {
  const [saved, setSaved] = useState(initial) // после первого сохранения форма редактирует созданный предмет
  const [name, setName] = useState(initial?.name ?? '')
  const [itemType, setItemType] = useState<ItemType>(initial?.item_type ?? 'regular')
  const [rarityId, setRarityId] = useState(initial?.rarity_id ?? 0)
  const [classId, setClassId] = useState(initial?.item_class_id ?? 0)
  const [description, setDescription] = useState(initial?.description ?? '')
  const [amount, setAmount] = useState(String(initial?.properties?.amount ?? ''))
  const [rows, setRows] = useState<Row[]>(() =>
    Object.entries(initial?.properties ?? {})
      .filter(([key]) => !(initial?.item_type === 'currency_coupon' && key === 'amount'))
      .map(([key, value], index) => ({ key: index, name: key, value: String(value) })),
  )
  const [icon, setIcon] = useState<File | null>(null)
  const [message, setMessage] = useState('')
  const [busy, setBusy] = useState(false)

  const setRow = (key: number, patch: Partial<Row>) => setRows(rows.map((r) => (r.key === key ? { ...r, ...patch } : r)))

  function buildProperties(): Properties {
    const filled = rows.filter((r) => r.name.trim() || r.value.trim())
    if (filled.some((r) => !r.name.trim())) throw new Error('У характеристики не указано название')
    const names = filled.map((r) => r.name.trim())
    if (new Set(names).size !== names.length) throw new Error('Названия характеристик повторяются')
    const properties: Properties = Object.fromEntries(filled.map((r) => [r.name.trim(), r.value.trim()]))
    if (itemType === 'currency_coupon') {
      const value = parsePrice(amount)
      if (value === null || Number.isNaN(value)) throw new Error('Номинал купона - целое положительное число')
      properties.amount = value // бэкенд требует именно число
    }
    return properties
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    setBusy(true)
    setMessage('')
    try {
      const payload = {
        item_type: itemType,
        name,
        rarity_id: rarityId,
        item_class_id: classId,
        description: description.trim() || null,
        properties: buildProperties(),
      }
      const item = saved ? await itemApi.update(saved.id, payload) : await itemApi.create(payload)
      setSaved(item)
      // Иконка загружается отдельным запросом, когда у предмета уже есть id
      if (icon) {
        setSaved(await itemApi.uploadIcon(item.id, icon))
        setIcon(null)
        form.querySelector<HTMLInputElement>('input[type=file]')!.value = ''
      }
      setMessage('Предмет сохранён')
    } catch (e) {
      setMessage(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={submit}>
      <h1>{saved ? 'Редактирование предмета' : 'Новый предмет'}</h1>
      {saved && <img src={assetUrl(saved.icon)} alt="Текущая иконка" width={128} height={128} />}
      <label>
        Иконка
        <input type="file" accept="image/png,image/jpeg,image/webp,image/gif" onChange={(e) => setIcon(e.target.files?.[0] ?? null)} />
      </label>
      <label>
        Название
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={100} required />
      </label>
      <label>
        Назначение
        <select value={itemType} onChange={(e) => setItemType(e.target.value as ItemType)}>
          {Object.entries(itemTypes).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Редкость
        <select value={rarityId || ''} onChange={(e) => setRarityId(Number(e.target.value))} required>
          <option value="" disabled>
            выберите…
          </option>
          {data.rarities.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Тип
        <select value={classId || ''} onChange={(e) => setClassId(Number(e.target.value))} required>
          <option value="" disabled>
            выберите…
          </option>
          {data.groups.map((group) => (
            <optgroup key={group.id} label={group.name}>
              {data.classes
                .filter((c) => c.group_id === group.id)
                .map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name}
                  </option>
                ))}
            </optgroup>
          ))}
        </select>
      </label>
      <label>
        Описание
        <textarea value={description} onChange={(e) => setDescription(e.target.value)} maxLength={255} />
      </label>
      {itemType === 'currency_coupon' && (
        <label>
          Номинал купона
          <input inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value)} required />
        </label>
      )}

      <fieldset>
        <legend>Характеристики</legend>
        {rows.map((row) => (
          <div key={row.key}>
            <input placeholder="Характеристика" value={row.name} onChange={(e) => setRow(row.key, { name: e.target.value })} />
            <input placeholder="Значение" value={row.value} onChange={(e) => setRow(row.key, { value: e.target.value })} />
            <button type="button" onClick={() => setRows(rows.filter((r) => r.key !== row.key))}>
              Убрать
            </button>
          </div>
        ))}
        <button type="button" onClick={() => setRows([...rows, { key: Math.max(-1, ...rows.map((r) => r.key)) + 1, name: '', value: '' }])}>
          Добавить характеристику
        </button>
      </fieldset>

      {message && <p role="status">{message}</p>}
      <button type="submit" disabled={busy}>
        Сохранить предмет
      </button>
    </form>
  )
}
