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
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="w-full py-2 px-4 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-100 font-medium text-sm transition"
      >
        Создать лот
      </button>
    )
  }

  // Продавец получит 95% суммы сделки, округление вниз
  const payout = (price: number) => formatMoney(Math.floor(price * 0.95))
  const validationProblem = problem()

  return (
    <form
      onSubmit={submit}
      className="bg-[#0e0f11] border border-zinc-800 rounded-xl p-4 flex flex-col gap-3"
    >
      <label className="flex flex-col gap-1 text-xs text-zinc-400">
        <span>Время жизни</span>
        <select
          value={duration}
          onChange={(e) => setDuration(Number(e.target.value))}
          className="w-full"
        >
          {DURATIONS.map((hours) => (
            <option key={hours} value={hours}>
              {hours} ч
            </option>
          ))}
        </select>
      </label>

      <div className="grid grid-cols-2 gap-2.5">
        <label className="flex flex-col gap-1 text-xs text-zinc-400">
          <span>Цена ставки</span>
          <input
            inputMode="numeric"
            placeholder="Необязательно"
            value={bidText}
            onChange={(e) => setBidText(e.target.value)}
            className="w-full font-mono"
          />
        </label>

        <label className="flex flex-col gap-1 text-xs text-zinc-400">
          <span>Цена выкупа</span>
          <input
            inputMode="numeric"
            placeholder="Необязательно"
            value={buyoutText}
            onChange={(e) => setBuyoutText(e.target.value)}
            className="w-full font-mono"
          />
        </label>
      </div>

      <p
        className={`text-xs rounded-lg px-3 py-2 border ${
          validationProblem
            ? 'bg-zinc-900/80 border-zinc-800 text-zinc-400'
            : 'bg-emerald-950/30 border-emerald-900/50 text-emerald-300'
        }`}
      >
        {validationProblem ??
          (buyout !== null
            ? `При выкупе вы получите ${payout(buyout)}`
            : `Минимум вы получите ${payout(bid!)}`)}
      </p>

      {error && (
        <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-3 py-2 rounded-lg text-xs">
          {error}
        </p>
      )}

      <div className="flex items-center gap-2 pt-1">
        <button
          type="submit"
          disabled={busy || validationProblem !== null}
          className="flex-1 py-2 px-3 rounded-lg text-sm"
        >
          {busy ? 'Создание…' : 'Выставить'}
        </button>
        <button
          type="button"
          onClick={() => setOpen(false)}
          className="py-2 px-3 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-300 text-sm font-medium transition"
        >
          Отмена
        </button>
      </div>
    </form>
  )
}

