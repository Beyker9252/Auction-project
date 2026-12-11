import { useCallback, useEffect, useRef, useState } from 'react'
import { errorMessage } from '../utils/format.ts'

interface State<T> {
  key: string
  data?: T
  error?: string
}

/**
 * Загрузка данных. Запрос повторяется при смене key и, если задан intervalMs, по таймеру.
 * key === null - не загружать. Опоздавшие ответы отбрасываются.
 */
export function useLoad<T>(key: string | null, loader: () => Promise<T>, intervalMs?: number) {
  const [state, setState] = useState<State<T> | null>(null)
  const loaderRef = useRef(loader)
  const keyRef = useRef(key)
  const sent = useRef(0)
  const applied = useRef(0)

  useEffect(() => {
    loaderRef.current = loader
    keyRef.current = key
  })

  const reload = useCallback(async () => {
    const requestKey = keyRef.current
    if (requestKey === null) return
    const number = ++sent.current
    const isStale = () => number < applied.current || requestKey !== keyRef.current
    try {
      const data = await loaderRef.current()
      if (isStale()) return
      applied.current = number
      setState({ key: requestKey, data })
    } catch (error) {
      if (isStale()) return
      applied.current = number
      setState((old) => ({ key: requestKey, data: old?.key === requestKey ? old.data : undefined, error: errorMessage(error) }))
    }
  }, [])

  useEffect(() => {
    void reload()
    if (!intervalMs || key === null) return
    const timer = setInterval(() => void reload(), intervalMs)
    return () => clearInterval(timer)
  }, [key, intervalMs, reload])

  const current = state && state.key === key ? state : null
  return { data: current?.data, error: current?.error, reload }
}
