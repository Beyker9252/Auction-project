//Типы дублируют схемы pydantic бекэнда
export type ItemType = 'regular' | 'item_case' | 'currency_case' | 'currency_coupon'
export type Properties = Record<string, string | number>

export interface ListResponse<T> {
  total: number
  items: T[]
}

export interface Group {
  id: number
  name: string
}

export interface GroupWithClasses extends Group {
  item_class: ItemClass[]
}

export interface ItemClass {
  id: number
  name: string
  group_id: number | null
}

export interface Rarity {
  id: number
  name: string
  color: string
}

export interface RarityFull extends Rarity {
  weight: number
}

export interface ItemShort {
  id: string
  name: string
  rarity: Rarity
  item_class_id: number
  icon: string
}

export interface PricePoint {
  date: string
  amount: number
}

export interface ItemDetail {
  name: string
  rarity: Rarity
  item_class: ItemClass
  description: string | null
  properties: Properties | null
  is_usable: boolean
  icon: string
  price_history: PricePoint[]
}

export interface ItemData {
  item_type: ItemType
  name: string
  rarity_id: number
  item_class_id: number
  description: string | null
  properties: Properties
}

export interface ItemRead extends ItemData {
  id: string
  is_usable: boolean
  icon: string
}

export interface UseItemResult {
  detail: string
  dropped_item: ItemShort | null
}

export interface Profile {
  avatar: string
  about: string | null
  registered_at: string
}

export interface PublicUser {
  id: string
  username: string
  profile: Profile
}

export interface Me extends PublicUser {
  is_admin: boolean
  balance: number
  last_gift: string | null
}

export interface InventorySlot {
  id: number //У одинаковых предметов id слота совпадает
  item: ItemShort
}

export interface InventorySlotDetail {
  id: number
  is_transferable: boolean
  item: ItemDetail
}

export interface Lot {
  id: number
  item: ItemShort
  seller_username: string
  bidder_id: string | null
  date: string
  bid_price: number | null
  buyout_price: number | null
}

export interface LotDetail extends Omit<Lot, 'item'> {
  item: ItemDetail
  seller: PublicUser
}

export interface HistorySlot {
  id: number
  item: ItemShort
  date: string
  amount: number
}

export interface HistoryDetail {
  id: number
  item: ItemDetail
  seller: { id: string; username: string } | null
  buyer: { id: string; username: string } | null
  date: string
  amount: number
}

export interface Notification {
  id: number
  date: string
  has_read: boolean
  title: string | null
  text: string
}
