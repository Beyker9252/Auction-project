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
    <div role="group" aria-label="Сортировка">
      {keys.map((key) => (
        <button key={key} type="button" aria-pressed={sort.key === key} onClick={() => click(key)}>
          {sort.key === key ? <strong>{labels[key]}</strong> : labels[key]} {sort.asc[key] ? '↑' : '↓'}
        </button>
      ))}
    </div>
  )
}
