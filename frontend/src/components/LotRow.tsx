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
    <li data-selected={selected} data-my-bid={leading} className="list-none">
      <button
        type="button"
        onClick={onSelect}
        aria-expanded={selected}
        className={`w-full text-left p-3.5 rounded-xl border transition flex flex-col sm:flex-row sm:items-center justify-between gap-3.5 ${
          selected
            ? 'bg-zinc-800/90 border-amber-500/80 ring-1 ring-amber-500/40'
            : 'bg-[#151619] border-[#222428] hover:border-zinc-700'
        } ${leading ? 'border-l-4 border-l-emerald-500' : ''}`}
      >
        {/* Левая часть: иконка + название + редкость */}
        <div className="flex items-center gap-3.5 min-w-0 flex-1">
          <div className="w-12 h-12 rounded-lg bg-[#0e0f11] border border-zinc-800/90 p-1.5 flex items-center justify-center shrink-0">
            <img
              src={assetUrl(lot.item.icon)}
              alt=""
              width={48}
              height={48}
              className="max-h-full max-w-full object-contain"
            />
          </div>

          <div className="flex flex-col min-w-0 gap-1">
            <div className="flex items-center gap-2 min-w-0">
              <span className="font-semibold text-sm text-zinc-100 truncate">{lot.item.name}</span>
              {leading && (
                <mark className="bg-emerald-950/90 border border-emerald-700/60 text-emerald-300 text-[11px] font-medium px-2 py-0.5 rounded-md shrink-0">
                  ваша ставка
                </mark>
              )}
            </div>

            <div className="flex items-center gap-2 text-xs">
              <RarityName rarity={lot.item.rarity} />
              <span className="text-zinc-700">•</span>
              <time className="font-mono text-zinc-400">
                {formatDuration(parseUtc(lot.date) - now)}
              </time>
            </div>
          </div>
        </div>

        {/* Правая часть: ставка и выкуп */}
        <div className="flex sm:flex-col items-center sm:items-end justify-between sm:justify-center gap-1 pt-2 sm:pt-0 border-t sm:border-t-0 border-zinc-800/70 shrink-0 text-xs">
          <div className="flex items-center gap-1.5">
            <span className="text-zinc-500">ставка:</span>
            <span className="font-mono font-medium text-zinc-200">
              {lot.bid_price === null ? '—' : formatMoney(lot.bid_price)}
            </span>
          </div>

          <div className="flex items-center gap-1.5">
            <span className="text-zinc-500">выкуп:</span>
            <span className="font-mono font-semibold text-amber-400">
              {lot.buyout_price === null ? '—' : formatMoney(lot.buyout_price)}
            </span>
          </div>
        </div>
      </button>
    </li>
  )
}
