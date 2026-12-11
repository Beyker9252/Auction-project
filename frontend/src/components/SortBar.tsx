export type SortKey = 'name' | 'date' | 'bid_price' | 'buyout_price' | 'rarity' | 'item_class'

export interface Sort {
  key: SortKey
  asc: Record<SortKey, boolean>
}

export const defaultSort: Sort = {
  key: 'name',
  asc: {
    name: true,
    date: true,
    bid_price: true,
    buyout_price: true,
    rarity: true,
    item_class: true,
  },
}

const labels: Record<SortKey, string> = {
  name: 'название',
  date: 'время',
  bid_price: 'ставка',
  buyout_price: 'выкуп',
  rarity: 'редкость',
  item_class: 'класс',
}

interface Props {
  sort: Sort
  keys?: SortKey[]
  onChange: (sort: Sort) => void
}

export default function SortBar({ sort, keys = ['name', 'date', 'bid_price', 'buyout_price'], onChange }: Props) {
  const click = (key: SortKey) =>
    onChange(key === sort.key ? { key, asc: { ...sort.asc, [key]: !sort.asc[key] } } : { ...sort, key })

  return (
    <div role="group" aria-label="Сортировка" className="flex flex-wrap items-center gap-2">
      <span className="text-xs text-zinc-500 mr-1">Сортировка:</span>
      {keys.map((key) => {
        const active = sort.key === key
        return (
          <button
            key={key}
            type="button"
            aria-pressed={active}
            onClick={() => click(key)}
            className={`px-3 py-1.5 rounded-lg text-xs border transition inline-flex items-center gap-1.5 capitalize ${
              active
                ? 'bg-amber-500/15 border-amber-500/60 text-amber-400 font-semibold'
                : 'bg-[#0e0f11] hover:bg-zinc-800 border-zinc-800/90 text-zinc-400 hover:text-zinc-200 font-medium'
            }`}
          >
            <span>{labels[key]}</span>
            <span className="font-mono text-[11px]">{sort.asc[key] ? '↑' : '↓'}</span>
          </button>
        )
      })}
    </div>
  )
}

