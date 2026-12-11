import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { PricePoint } from '../types.ts'
import { formatDate, formatMoney } from '../utils/format.ts'

export default function PriceChart({ history }: { history: PricePoint[] }) {
  if (history.length === 0) {
    return <p className="py-6 text-center text-zinc-500 text-xs">Сделок ещё не было</p>
  }

  // По оси X порядковый номер: у двух сделок может быть одинаковое время
  const data = history.map((point, index) => ({ index, label: formatDate(point.date), amount: point.amount }))
  const label = (index: unknown) => data[Number(index)]?.label ?? ''

  return (
    <ResponsiveContainer width="100%" height={220}>
      <LineChart data={data} margin={{ top: 8, right: 8, left: -16, bottom: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#27272a" vertical={false} />
        <XAxis
          dataKey="index"
          tickFormatter={label}
          stroke="#71717a"
          fontSize={11}
          tickLine={false}
          axisLine={{ stroke: '#27272a' }}
        />
        <YAxis
          allowDecimals={false}
          stroke="#71717a"
          fontSize={11}
          tickLine={false}
          axisLine={false}
        />
        <Tooltip
          labelFormatter={label}
          formatter={(value) => [formatMoney(Number(value)), 'Сумма']}
          contentStyle={{
            backgroundColor: '#151619',
            borderColor: '#27272a',
            borderRadius: '0.75rem',
            fontSize: '12px',
            color: '#f4f4f5',
          }}
          itemStyle={{ color: '#fbbf24', fontFamily: 'monospace', fontWeight: 600 }}
          labelStyle={{ color: '#a1a1aa', marginBottom: '4px' }}
        />
        <Line
          type="monotone"
          dataKey="amount"
          stroke="#f59e0b"
          strokeWidth={2}
          dot={{ r: 3, fill: '#f59e0b', strokeWidth: 0 }}
          activeDot={{ r: 5, fill: '#fbbf24' }}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}

