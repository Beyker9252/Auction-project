import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { lotApi } from '../api/endpoints.ts'
import { useAuth } from '../auth/AuthContext.tsx'
import { useLoad } from '../hooks/useLoad.ts'
import type { Lot, LotDetail } from '../types.ts'
import { errorMessage, parsePrice } from '../utils/format.ts'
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

  if (error) return <p role="alert">{error}</p>
  if (!data) return <p>Загрузка…</p>

  const canTrade = me !== null && me.id !== data.seller.id
  const leading = Boolean(me && data.bidder_id === me.id)

  return (
    <ItemDetails item={data.item}>
      <p>
        Продавец: <Link to={`/profile/${data.seller.id}`}>{data.seller.username}</Link>
      </p>
      {canTrade && <TradeForm lot={data} leading={leading} onDone={handleTradeDone} />}
      {me?.id === data.seller.id && (
        <button type="button" disabled={busy} onClick={cancel}>
          Отменить лот
        </button>
      )}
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
    <form onSubmit={submit}>
      {lot.bid_price !== null && (
        <>
          <input
            inputMode="numeric"
            aria-label="Сумма ставки"
            placeholder={`от ${lot.bid_price}`}
            value={value}
            onChange={(e) => setValue(e.target.value)}
          />
          <button type="submit" disabled={busy || problem !== null}>
            сделать ставку
          </button>
          {problem && <small>{problem}</small>}
        </>
      )}
      {lot.buyout_price !== null && (
        <>
          <button
            type="button"
            disabled={busy || balance < lot.buyout_price}
            onClick={() => run(() => lotApi.buyout(lot.id))}
          >
            выкупить лот
          </button>
          {balance < lot.buyout_price && <small>Не хватает средств для выкупа</small>}
        </>
      )}
    </form>
  )
}
