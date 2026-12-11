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
    <li data-selected={selected}>
      <button type="button" onClick={onSelect} aria-pressed={selected}>
        <img src={assetUrl(item.icon)} alt="" width={48} height={48} />
        <span>{item.name}</span> <RarityName rarity={item.rarity} />
      </button>
    </li>
  )
}
