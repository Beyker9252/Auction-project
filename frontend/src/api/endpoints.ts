//Все обращения к бекэнду
//Слэши в конце путей важны и повторяют роутеры как есть
import type {
  ListResponse,
  Group, GroupWithClasses,
  ItemClass,
  Rarity, RarityFull,
  ItemShort, ItemDetail, ItemData, ItemRead, UseItemResult,
  Profile, PublicUser, Me,
  InventorySlot, InventorySlotDetail,
  Lot, LotDetail,
  HistoryDetail, HistorySlot,
  Notification
}
from '../types.ts'
import { request } from './client.ts'


type Message = { detail: string }

export type SortOrder = 'asc' | 'desc'
export type LotSortBy = 'name' | 'date' | 'bid_price' | 'buyout_price'
export type ItemSortBy = 'name' | 'rarity' | 'item_class'

//Собирает параметры фильтрации в полноценный get-запрос
function query(params: Record<string, number[] | string | undefined | null>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (Array.isArray(value)) value.forEach((v) => search.append(key, String(v)))
    else if (value !== undefined && value !== null && value !== '') search.append(key, value)
  }
  const text = search.toString()
  return text ? `?${text}` : ''
}

export interface ServerFilters {
  search?: string
  rarity_ids?: number[]
  group_ids?: number[]
  item_class_ids?: number[]
}

export interface LotListParams extends ServerFilters {
  sort_by?: LotSortBy
  sort_order?: SortOrder
}

export interface ItemListParams extends ServerFilters {
  sort_by?: ItemSortBy
  sort_order?: SortOrder
}

export const authApi = {
  register: (username: string, password: string, passconf: string) =>
    request<Me>('/users/register', { method: 'POST', json: { username, password, passconf } }),
  login: (username: string, password: string) =>
    request<{ access_token: string }>('/users/login', { method: 'POST', body: new URLSearchParams({ username, password }) }),
  me: () => request<Me>('/users/me'),
}

export const userApi = {
  detail: (id: string) => request<PublicUser>(`/users/${encodeURIComponent(id)}/detail`),
  claimGift: () => request<Message>('/users/me/gift', { method: 'POST' }),
  updateAbout: (about: string) => request<Profile>('/profiles/me', { method: 'PATCH', json: { about } }),
  uploadAvatar: (file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<Profile>('/profiles/me/avatar', { method: 'POST', body })
  },
  deleteAvatar: () => request<Profile>('/profiles/me/avatar', { method: 'DELETE' }),
}

export const itemApi = {
  list: (params?: ItemListParams) =>
    request<ListResponse<ItemShort>>(`/items/filter${query({ ...params })}`).then((r) => r.items),
  detail: (id: string) => request<ItemDetail>(`/items/${id}/detail`),
  adminGet: (id: string) => request<ItemRead>(`/items/ADMIN/${id}`),
  create: (data: ItemData) => request<ItemRead>('/items/ADMIN/', { method: 'POST', json: data }),
  update: (id: string, data: ItemData) => request<ItemRead>(`/items/ADMIN/${id}`, { method: 'PATCH', json: data }),
  uploadIcon: (id: string, file: File) => {
    const body = new FormData()
    body.append('file', file)
    return request<ItemRead>(`/items/ADMIN/${id}/icon`, { method: 'POST', body })
  },
  remove: (id: string) => request<void>(`/items/ADMIN/${id}`, { method: 'DELETE' }),
}

export const lotApi = {
  list: (params: LotListParams) => request<Lot[]>(`/lots${query({ ...params })}`),
  byUser: (userId: string) => request<Lot[]>(`/lots/user/${userId}`),
  detail: (id: number) => request<LotDetail>(`/lots/${id}`),
  create: (data: { inventory_id: number; duration_hours: number; bid_price: number | null; buyout_price: number | null }) =>
    request<Lot>('/lots', { method: 'POST', json: data }),
  bid: (id: number, bid_amount: number) => request<Message>(`/lots/${id}/bid`, { method: 'POST', json: { bid_amount } }),
  buyout: (id: number) => request<Message>(`/lots/${id}/buyout`, { method: 'POST' }),
  cancel: (id: number) => request<Message>(`/lots/${id}`, { method: 'DELETE' }),
}

export const inventoryApi = {
  byUser: (userId: string) => request<InventorySlot[]>(`/inventory/${userId}`),
  slot: (slotId: number) => request<InventorySlotDetail>(`/inventory/slot/${slotId}`),
  use: (slotId: number) => request<UseItemResult>(`/inventory/slot/${slotId}/use`, { method: 'POST' }),
  drop: (slotId: number) => request<Message>(`/inventory/slot/${slotId}`, { method: 'DELETE' }),
}

export const historyApi = {
  mine: () => request<HistorySlot[]>('/history/me'),
  adminByUser: (userId: string) => request<HistorySlot[]>(`/history/ADMIN/user/${userId}`),
  detail: (id: number) => request<HistoryDetail>(`/history/${id}`),
}

export const notificationApi = {
  list: () => request<ListResponse<Notification>>('/notifications/').then((r) => r.items),
  unreadCount: () => request<{ unread_count: number }>('/notifications/unread-count').then((r) => r.unread_count),
  readAll: () => request<Message>('/notifications/read-all', { method: 'PATCH' }),
  remove: (id: number) => request<Message>(`/notifications/${id}`, { method: 'DELETE' }),
  removeAll: () => request<Message>('/notifications', { method: 'DELETE' }),
}

export const dictionaryApi = {
  groupsWithClasses: () => request<{ items: GroupWithClasses[] }>('/groups/with-classes').then((r) => r.items),
  publicRarities: () => request<ListResponse<Rarity>>('/rarities').then((r) => r.items),
  rarities: () => request<ListResponse<RarityFull>>('/rarities/ADMIN/').then((r) => r.items),
  createRarity: (data: Omit<RarityFull, 'id'>) => request<RarityFull>('/rarities/ADMIN/', { method: 'POST', json: data }),
  updateRarity: (id: number, data: Omit<RarityFull, 'id'>) =>
    request<RarityFull>(`/rarities/ADMIN/${id}`, { method: 'PATCH', json: data }),
  removeRarity: (id: number) => request<void>(`/rarities/ADMIN/${id}`, { method: 'DELETE' }),

  groups: () => request<ListResponse<Group>>('/groups/ADMIN').then((r) => r.items),
  createGroup: (name: string) => request<Group>('/groups/ADMIN', { method: 'POST', json: { name } }),
  updateGroup: (id: number, name: string) => request<Group>(`/groups/ADMIN/${id}`, { method: 'PATCH', json: { name } }),
  removeGroup: (id: number) => request<void>(`/groups/ADMIN/${id}`, { method: 'DELETE' }),

  classes: () => request<ListResponse<ItemClass>>('/item_classes/ADMIN/').then((r) => r.items),
  createClass: (data: { name: string; group_id: number }) =>
    request<ItemClass>('/item_classes/ADMIN/', { method: 'POST', json: data }),
  updateClass: (id: number, data: { name: string; group_id: number }) =>
    request<ItemClass>(`/item_classes/ADMIN/${id}`, { method: 'PATCH', json: data }),
  removeClass: (id: number) => request<void>(`/item_classes/ADMIN/${id}`, { method: 'DELETE' }),
}
