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

  if (loading) {
    return (
      <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
        Загрузка…
      </div>
    )
  }

  if (!isAdmin) {
    return (
      <div className="bg-[#151619] border border-[#222428] rounded-xl p-6 text-zinc-400 text-sm">
        Редактировать справочник может только администратор.
      </div>
    )
  }

  const error = dictionaries.error ?? item.error
  if (error) {
    return (
      <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-4 py-3 rounded-xl text-sm">
        {error}
      </p>
    )
  }

  if (!dictionaries.data || (itemId && !item.data)) {
    return (
      <div className="bg-[#151619] border border-[#222428] rounded-xl p-12 text-center text-zinc-500 text-sm">
        Загрузка…
      </div>
    )
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <Link
          to="/catalog"
          className="inline-flex items-center gap-2 text-sm font-medium text-zinc-400 hover:text-amber-400 transition"
        >
          ← К справочнику
        </Link>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-7 flex flex-col gap-4">
          <ItemForm key={formNumber} initial={item.data} data={dictionaries.data} />
          {!itemId && (
            <button
              type="button"
              onClick={() => setFormNumber(formNumber + 1)}
              className="w-full py-2.5 px-4 rounded-xl bg-[#151619] hover:bg-zinc-800 border border-[#222428] text-zinc-300 text-sm font-medium transition"
            >
              Очистить форму для следующего предмета
            </button>
          )}
        </div>

        <div className="lg:col-span-5 bg-[#151619] border border-[#222428] rounded-xl p-5">
          <Dictionaries data={dictionaries.data} onChanged={dictionaries.reload} />
        </div>
      </div>
    </div>
  )
}

type Row = { key: number; name: string; value: string }

function ItemForm({ initial, data }: { initial?: ItemRead; data: DictionaryData }) {
  const [saved, setSaved] = useState(initial)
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

  const setRow = (key: number, patch: Partial<Row>) =>
    setRows(rows.map((r) => (r.key === key ? { ...r, ...patch } : r)))

  function buildProperties(): Properties {
    const filled = rows.filter((r) => r.name.trim() || r.value.trim())
    if (filled.some((r) => !r.name.trim())) throw new Error('У характеристики не указано название')
    const names = filled.map((r) => r.name.trim())
    if (new Set(names).size !== names.length) throw new Error('Названия характеристик повторяются')
    const properties: Properties = Object.fromEntries(filled.map((r) => [r.name.trim(), r.value.trim()]))
    if (itemType === 'currency_coupon') {
      const value = parsePrice(amount)
      if (value === null || Number.isNaN(value)) throw new Error('Номинал купона - целое положительное число')
      properties.amount = value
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
    <form
      onSubmit={submit}
      className="bg-[#151619] border border-[#222428] rounded-xl p-6 flex flex-col gap-4"
    >
      <h1 className="m-0">{saved ? 'Редактирование предмета' : 'Новый предмет'}</h1>

      {saved && (
        <div className="w-32 h-32 bg-[#0e0f11] border border-zinc-800 rounded-xl p-3 flex items-center justify-center">
          <img
            src={assetUrl(saved.icon)}
            alt="Текущая иконка"
            width={128}
            height={128}
            className="max-h-full max-w-full object-contain"
          />
        </div>
      )}

      <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
        <span>Иконка</span>
        <input
          type="file"
          accept="image/png,image/jpeg,image/webp,image/gif"
          onChange={(e) => setIcon(e.target.files?.[0] ?? null)}
          className="file:mr-3 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-zinc-800 file:text-zinc-200 hover:file:bg-zinc-700 cursor-pointer"
        />
      </label>

      <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
        <span>Название</span>
        <input value={name} onChange={(e) => setName(e.target.value)} maxLength={100} required className="w-full" />
      </label>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Назначение</span>
          <select value={itemType} onChange={(e) => setItemType(e.target.value as ItemType)} className="w-full">
            {Object.entries(itemTypes).map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Редкость</span>
          <select value={rarityId || ''} onChange={(e) => setRarityId(Number(e.target.value))} required className="w-full">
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

        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Тип</span>
          <select value={classId || ''} onChange={(e) => setClassId(Number(e.target.value))} required className="w-full">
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
      </div>

      <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
        <span>Описание</span>
        <textarea
          value={description}
          onChange={(e) => setDescription(e.target.value)}
          maxLength={255}
          rows={3}
          className="w-full resize-y"
        />
      </label>

      {itemType === 'currency_coupon' && (
        <label className="flex flex-col gap-1.5 text-sm text-zinc-400">
          <span>Номинал купона</span>
          <input inputMode="numeric" value={amount} onChange={(e) => setAmount(e.target.value)} required className="w-full" />
        </label>
      )}

      <fieldset className="border border-zinc-800 rounded-xl p-4 flex flex-col gap-3">
        <legend className="px-2 text-xs font-semibold uppercase tracking-wider text-zinc-400">
          Характеристики
        </legend>

        {rows.map((row) => (
          <div key={row.key} className="flex items-center gap-2">
            <input
              placeholder="Характеристика"
              value={row.name}
              onChange={(e) => setRow(row.key, { name: e.target.value })}
              className="flex-1 min-w-0"
            />
            <input
              placeholder="Значение"
              value={row.value}
              onChange={(e) => setRow(row.key, { value: e.target.value })}
              className="flex-1 min-w-0"
            />
            <button
              type="button"
              onClick={() => setRows(rows.filter((r) => r.key !== row.key))}
              className="px-3 py-2 rounded-lg bg-red-950/50 hover:bg-red-900/70 border border-red-800/60 text-red-300 text-xs font-medium shrink-0 transition"
            >
              Убрать
            </button>
          </div>
        ))}

        <button
          type="button"
          onClick={() =>
            setRows([...rows, { key: Math.max(-1, ...rows.map((r) => r.key)) + 1, name: '', value: '' }])
          }
          className="self-start px-3 py-1.5 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-300 text-xs font-medium transition"
        >
          + Добавить характеристику
        </button>
      </fieldset>

      {message && (
        <p
          role="status"
          className="bg-emerald-950/50 border border-emerald-800/60 text-emerald-300 px-4 py-3 rounded-xl text-sm"
        >
          {message}
        </p>
      )}

      <button type="submit" disabled={busy} className="w-full py-2.5">
        {busy ? 'Сохранение…' : 'Сохранить предмет'}
      </button>
    </form>
  )
}
