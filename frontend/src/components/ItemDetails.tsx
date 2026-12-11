import type { ReactNode } from 'react'
import { assetUrl } from '../api/client.ts'
import type { ItemDetail } from '../types.ts'
import PriceChart from './PriceChart.tsx'
import RarityName from './RarityName.tsx'

// Окно подробностей общее для аукциона, справочника, инвентаря и истории
export default function ItemDetails({ item, children }: { item: ItemDetail; children?: ReactNode }) {
  const properties = Object.entries(item.properties ?? {})
  return (
    <article>
      <header>
        <img src={assetUrl(item.icon)} alt="" width={128} height={128} />
        <h2>{item.name}</h2>
        <p>
          {item.item_class.name}
        </p>
	<p>
	  <RarityName rarity={item.rarity} />
	</p>
      </header>
      {item.description && <p>{item.description}</p>}
      {properties.length > 0 && (
        <dl>
          {properties.map(([name, value]) => (
            <div key={name}>
              <dt>{name}: {value}</dt>
            </div>
          ))}
        </dl>
      )}
      {children}
      <h3>История сделок</h3>
      <PriceChart history={item.price_history} />
    </article>
  )
}
