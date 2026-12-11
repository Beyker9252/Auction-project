import type { ReactNode } from 'react'
import { assetUrl } from '../api/client.ts'
import type { ItemDetail } from '../types.ts'
import PriceChart from './PriceChart.tsx'
import RarityName from './RarityName.tsx'

// Окно подробностей общее для аукциона, справочника, инвентаря и истории
export default function ItemDetails({ item, children }: { item: ItemDetail; children?: ReactNode }) {
  const properties = Object.entries(item.properties ?? {})
  return (
    <article className="flex flex-col gap-4">
      <header className="flex flex-col items-center text-center gap-3 pb-4 border-b border-zinc-800/80">
        <div className="w-full h-40 bg-[#0e0f11] border border-zinc-800/90 rounded-xl p-4 flex items-center justify-center">
          <img
            src={assetUrl(item.icon)}
            alt=""
            width={128}
            height={128}
            className="max-h-full max-w-full object-contain drop-shadow-md"
          />
        </div>

        <div className="flex flex-col items-center gap-1">
          <h2 className="m-0 text-lg font-bold text-zinc-100 leading-snug">{item.name}</h2>
          <div className="flex items-center gap-2 text-xs">
            <span className="text-zinc-400">{item.item_class.name}</span>
            <span className="text-zinc-700">•</span>
            <RarityName rarity={item.rarity} />
          </div>
        </div>
      </header>

      {item.description && (
        <p className="text-sm text-zinc-400 leading-relaxed bg-[#0e0f11] border border-zinc-800/70 rounded-xl p-3">
          {item.description}
        </p>
      )}

      {properties.length > 0 && (
        <dl className="bg-[#0e0f11] border border-zinc-800/80 rounded-xl divide-y divide-zinc-800/70 text-xs">
          {properties.map(([name, value]) => (
            <div key={name} className="flex items-center justify-between gap-3 px-3.5 py-2">
              <dt className="text-zinc-400">{name}</dt>
              <dd className="font-mono font-medium text-zinc-200 text-right">{String(value)}</dd>
            </div>
          ))}
        </dl>
      )}

      {children}

      <div className="pt-3 border-t border-zinc-800/80 flex flex-col gap-2">
        <h3 className="m-0 text-xs font-semibold uppercase tracking-wider text-zinc-400">
          История сделок
        </h3>
        <div className="bg-[#0e0f11] border border-zinc-800/80 rounded-xl p-3">
          <PriceChart history={item.price_history} />
        </div>
      </div>
    </article>
  )
}

