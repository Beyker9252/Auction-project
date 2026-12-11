import { useAuth } from '../auth/AuthContext.tsx'
import { useNow } from '../hooks/useNow.ts'
import type { Lot } from '../types.ts'
import { parseUtc } from '../utils/format.ts'
import LotRow from './LotRow.tsx'

interface Props {
  lots: Lot[]
  selectedId: number | null
  onSelect: (id: number) => void
}

export default function LotList({ lots, selectedId, onSelect }: Props) {
  const { me } = useAuth()
  const now = useNow()
  //Истекшие лоты скрываются сразу, не дожидаясь следующего опроса сервера
  const alive = lots.filter((lot) => parseUtc(lot.date) > now)

  if (alive.length === 0) return <p>Лотов нет</p>
  return (
    <ul>
      {alive.map((lot) => (
        <LotRow
          key={lot.id}
          lot={lot}
          now={now}
          selected={lot.id === selectedId}
          leading={Boolean(me && lot.bidder_id === me.id)}
          onSelect={() => onSelect(lot.id)}
        />
      ))}
    </ul>
  )
}
