import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { lotApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import { useLoad } from '../hooks/useLoad.ts'
import type { Lot, LotDetail } from '../types.ts'
import { errorMessage, formatMoney, parsePrice } from '../utils/format.ts'
import ItemDetails from './ItemDetails.tsx'

interface Props {
  lot: Lot
  onDone: (message: string) => void
}

export default function LotDetails({ lot, onDone }: Props) {
  const { me } = useAuth()
  const [busy, setBusy] = useState(false)
  const { data, error, reload } = useLoad(`lot-${lot.id}`, () => lotApi.detail(lot.id))

  async function cancel() {
    if (!window.confirm('Отменить лот и вернуть предмет в инвентарь?')) return
    setBusy(true)
    try {
      onDone((await lotApi.cancel(lot.id)).detail)
    } catch (e) {
      //Если уже есть ставка, бекэнд откажет
      onDone(errorMessage(e))
    } finally {
      setBusy(false)
    }
  }

  function handleTradeDone(message: string) {
    onDone(message)
    void reload()
  }

  if (error) {
    return (
      <p role="alert" className="bg-red-950/50 border border-red-800/60 text-red-300 px-3 py-2 rounded-lg text-xs">
        {error}
      </p>
    )
  }

  if (!data) {
    return <div className="py-12 text-center text-zinc-500 text-sm">Загрузка…</div>
  }

  const canTrade = me !== null && me.id !== data.seller.id
  const leading = Boolean(me && data.bidder_id === me.id)

  return (
    <ItemDetails item={data.item}>
      <div className="mt-2 pt-3 border-t border-zinc-800/80 flex flex-col gap-3">
        <div className="flex items-center justify-between text-xs bg-[#0e0f11] border border-zinc-800/80 rounded-xl px-3.5 py-2.5">
          <span className="text-zinc-500">Продавец:</span>
          <Link
            to={`/profile/${data.seller.id}`}
            className="font-medium text-zinc-200 hover:text-amber-400 transition"
          >
            {data.seller.username}
          </Link>
        </div>

        {leading && (
          <div className="bg-emerald-950/40 border border-emerald-800/60 text-emerald-300 text-xs font-medium px-3 py-2 rounded-xl text-center">
            Ваша ставка лидирует
          </div>
        )}

        {canTrade && <TradeForm lot={data} leading={leading} onDone={handleTradeDone} />}

        {me?.id === data.seller.id && (
          <button
            type="button"
            disabled={busy}
            onClick={cancel}
            className="w-full py-2 px-4 rounded-lg bg-red-950/60 hover:bg-red-900/80 border border-red-800/70 text-red-300 text-sm font-medium transition"
          >
            {busy ? 'Отмена…' : 'Отменить лот'}
          </button>
        )}
      </div>
    </ItemDetails>
  )
}

function TradeForm({
  lot,
  leading,
  onDone,
}: {
  lot: LotDetail
  leading: boolean
  onDone: (message: string) => void
}) {
  const { me } = useAuth()
  const [value, setValue] = useState('')
  const [busy, setBusy] = useState(false)
  const balance = me?.balance ?? 0
  const amount = parsePrice(value)

  //Причина, по которой ставку сделать нельзя (null - можно)
  function bidProblem(): string | null {
    if (lot.bid_price === null || amount === null) return ''
    if (Number.isNaN(amount)) return 'Введите целое положительное число'
    if (amount < lot.bid_price || (leading && amount === lot.bid_price)) return 'Ставка слишком мала'
    if (lot.buyout_price !== null && amount > lot.buyout_price) return 'Ставка не может быть больше цены выкупа'
    //Перебивая себя, юзер доплачивает только разницу
    //ставка по цене выкупа - выкуп за полную сумму
    const required = leading && amount !== lot.buyout_price ? amount - lot.bid_price : amount
    return required > balance ? 'Недостаточно средств' : null
  }

  const problem = bidProblem()

  async function run(action: () => Promise<{ detail: string }>) {
    setBusy(true)
    try {
      const result = await action()
      setValue('')
      onDone(result.detail)
    } catch (error) {
      // Например, лот успел выкупить другой игрок
      onDone(errorMessage(error))
    } finally {
      setBusy(false)
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (problem === null && amount !== null) void run(() => lotApi.bid(lot.id, amount))
  }

  return (
    <form
      onSubmit={submit}
      className="bg-[#0e0f11] border border-zinc-800 rounded-xl p-3.5 flex flex-col gap-3"
    >
      {lot.bid_price !== null && (
        <div className="flex flex-col gap-1.5">
          <div className="flex items-center justify-between text-xs">
            <span className="text-zinc-400">Текущая ставка:</span>
            <span className="font-mono font-semibold text-zinc-200">{formatMoney(lot.bid_price)}</span>
          </div>

          <div className="flex items-center gap-2">
            <input
              inputMode="numeric"
              aria-label="Сумма ставки"
              placeholder={`от ${lot.bid_price}`}
              value={value}
              onChange={(e) => setValue(e.target.value)}
              className="flex-1 min-w-0 font-mono text-sm py-2"
            />
            <button
              type="submit"
              disabled={busy || problem !== null}
              className="px-3.5 py-2 rounded-lg bg-[#1c1d21] hover:bg-zinc-800 border border-zinc-700 text-zinc-100 text-xs font-semibold shrink-0 capitalize transition"
            >
              Сделать ставку
            </button>
          </div>

          {problem && <small className="text-xs text-red-400">{problem}</small>}
        </div>
      )}

      {lot.buyout_price !== null && (
        <div className={`flex flex-col gap-1.5 ${lot.bid_price !== null ? 'pt-3 border-t border-zinc-800/80' : ''}`}>
          <button
            type="button"
            disabled={busy || balance < lot.buyout_price}
            onClick={() => run(() => lotApi.buyout(lot.id))}
            className="w-full py-2.5 px-4 rounded-lg bg-amber-500 hover:bg-amber-400 text-zinc-950 font-semibold text-sm capitalize transition flex items-center justify-center gap-2"
          >
            <span>Выкупить лот</span>
            <span className="font-mono font-bold">({formatMoney(lot.buyout_price)})</span>
          </button>
          {balance < lot.buyout_price && (
            <small className="text-xs text-red-400 text-center">Не хватает средств для выкупа</small>
          )}
        </div>
      )}
    </form>
  )
}
