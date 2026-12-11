import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { PricePoint } from '../types.ts'
import { formatDate, formatMoney } from '../utils/format.ts'

export default function PriceChart({ history }: { history: PricePoint[] }) {
  if (history.length === 0) return <p>Сделок ещу не было</p>

  // По оси X порядковый номер: у двух сделок может быть одинаковое время
  const data = history.map((point, index) => ({ index, label: formatDate(point.date), amount: point.amount }))
  const label = (index: unknown) => data[Number(index)]?.label ?? ''

  return (
    <ResponsiveContainer width="100%" height={250}>
      <LineChart data={data}>
        <CartesianGrid strokeDasharray="3 3" />
        <XAxis dataKey="index" tickFormatter={label} />
        <YAxis allowDecimals={false} />
        <Tooltip labelFormatter={label} formatter={(value) => [formatMoney(Number(value)), 'Сумма']} />
        <Line type="linear" dataKey="amount" isAnimationActive={false} />
      </LineChart>
    </ResponsiveContainer>
  )
}
