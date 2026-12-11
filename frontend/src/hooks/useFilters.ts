import { useEffect, useState } from 'react'
import type { ServerFilters } from '../api/endpoints.ts'

export interface Filters {
  search: string
  rarityIds: number[]
  classIds: number[]
}

export const emptyFilters: Filters = { search: '', rarityIds: [], classIds: [] }

export function useFilters(debounceMs = 350) {
  const [filters, setFilters] = useState<Filters>(emptyFilters)
  const [debouncedSearch, setDebouncedSearch] = useState('')

  useEffect(() => {
    const trimmed = filters.search.trim()
    if (!trimmed) {
      setDebouncedSearch('')
      return
    }
    const timer = setTimeout(() => setDebouncedSearch(trimmed), debounceMs)
    return () => clearTimeout(timer)
  }, [filters.search, debounceMs])

  const server: ServerFilters = {
    ...(debouncedSearch ? { search: debouncedSearch } : {}),
    rarity_ids: filters.rarityIds,
    item_class_ids: filters.classIds,
  }

  const serverKey = JSON.stringify(server)
  return { filters, setFilters, server, serverKey }
}
