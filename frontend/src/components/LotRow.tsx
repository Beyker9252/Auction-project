import { assetUrl } from '../api/client.ts'
import type { Lot } from '../types.ts'
import { formatDuration, formatMoney, parseUtc } from '../utils/format.ts'
import RarityName from './RarityName.tsx'

interface Props {
  lot: Lot
  now: number
  selected: boolean
  leading: boolean // моя ставка лидирующая
  onSelect: () => void
}

export default function LotRow({ lot, now, selected, leading, onSelect }: Props) {
  return (
    <li data-selected={selected} data-my-bid={leading}>
      <button type="button" onClick={onSelect} aria-expanded={selected}>
        <img src={assetUrl(lot.item.icon)} alt="" width={48} height={48} />
        <span>{lot.item.name}</span> <RarityName rarity={lot.item.rarity} />{' '}
        <time>{formatDuration(parseUtc(lot.date) - now)}</time>{' '}
        <span>ставка: {lot.bid_price === null ? '—' : formatMoney(lot.bid_price)}</span>{' '}
        <span>выкуп: {lot.buyout_price === null ? '—' : formatMoney(lot.buyout_price)}</span>
        {leading && <mark> ваша ставка</mark>}
      </button>
    </li>
  )
}
