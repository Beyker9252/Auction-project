import { useState, type FormEvent } from 'react'
import { lotApi } from '../api/endpoints.ts'
import { errorMessage, formatMoney, parsePrice } from '../utils/format.ts'

const DURATIONS = [1, 6, 12, 24]

export default function CreateLotForm({ slotId, onDone }: { slotId: number; onDone: (message: string) => void }) {
  const [open, setOpen] = useState(false)
  const [duration, setDuration] = useState(DURATIONS[0])
  const [bidText, setBidText] = useState('')
  const [buyoutText, setBuyoutText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const bid = parsePrice(bidText)
  const buyout = parsePrice(buyoutText)

  function problem(): string | null {
    if (Number.isNaN(bid) || Number.isNaN(buyout)) return 'Цены - целые положительные числа'
    if (bid === null && buyout === null) return 'Укажите цену ставки, цену выкупа или обе'
    if (bid !== null && buyout !== null && bid >= buyout) return 'Ставка должна быть меньше выкупа'
    return null
  }

  async function submit(event: FormEvent) {
    event.preventDefault()
    if (problem() !== null) return
    setBusy(true)
    setError('')
    try {
      await lotApi.create({ inventory_id: slotId, duration_hours: duration, bid_price: bid, buyout_price: buyout })
      onDone('Лот создан')
    } catch (e) {
      setError(errorMessage(e))
      setBusy(false)
    }
  }

  if (!open) {
    return (
      <button type="button" onClick={() => setOpen(true)}>
        Создать лот
      </button>
    )
  }

  // Продавец получит 95% суммы сделки, округление вниз
  const payout = (price: number) => formatMoney(Math.floor(price * 0.95))

  return (
    <form onSubmit={submit}>
      <label>
        Время жизни
        <select value={duration} onChange={(e) => setDuration(Number(e.target.value))}>
          {DURATIONS.map((hours) => (
            <option key={hours} value={hours}>
              {hours} ч
            </option>
          ))}
        </select>
      </label>
      <label>
        Цена ставки
        <input inputMode="numeric" value={bidText} onChange={(e) => setBidText(e.target.value)} />
      </label>
      <label>
        Цена выкупа
        <input inputMode="numeric" value={buyoutText} onChange={(e) => setBuyoutText(e.target.value)} />
      </label>
      <p>{problem() ?? (buyout !== null ? `При выкупе вы получите ${payout(buyout)}` : `Минимум вы получите ${payout(bid!)}`)}</p>
      {error && <p role="alert">{error}</p>}
      <button type="submit" disabled={busy || problem() !== null}>
        Выставить
      </button>
      <button type="button" onClick={() => setOpen(false)}>
        Отмена
      </button>
    </form>
  )
}
