import type { Rarity } from '../types.ts'

// Цвет редкости - данные из БД, а не оформление
export default function RarityName({ rarity }: { rarity: Rarity }) {
  return (
    <span style={{ color: rarity.color }} className="font-semibold tracking-wide">
      {rarity.name}
    </span>
  )
}
