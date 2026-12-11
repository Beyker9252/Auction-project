import { assetUrl } from '../api/client.ts'
import type { ItemShort } from '../types.ts'
import RarityName from './RarityName.tsx'

interface Props {
  item: ItemShort
  selected: boolean
  onSelect: () => void
}

export default function ItemRow({ item, selected, onSelect }: Props) {
  return (
    <li data-selected={selected} className="list-none">
      <button
        type="button"
        onClick={onSelect}
        aria-pressed={selected}
        className={`w-full text-left p-3 rounded-xl border transition flex items-center gap-3.5 ${
          selected
            ? 'bg-zinc-800/90 border-amber-500/80 ring-1 ring-amber-500/40'
            : 'bg-[#151619] border-[#222428] hover:border-zinc-700'
        }`}
      >
        <div className="w-12 h-12 rounded-lg bg-[#0e0f11] border border-zinc-800/90 p-1.5 flex items-center justify-center shrink-0">
          <img
            src={assetUrl(item.icon)}
            alt=""
            width={48}
            height={48}
            className="max-h-full max-w-full object-contain"
          />
        </div>

        <div className="flex flex-col min-w-0 flex-1 gap-0.5">
          <span className="font-semibold text-sm text-zinc-100 truncate">{item.name}</span>
          <span className="text-xs">
            <RarityName rarity={item.rarity} />
          </span>
        </div>
      </button>
    </li>
  )
}
