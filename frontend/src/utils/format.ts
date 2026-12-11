// Бекэнд отдаёт время в UTC без суффикса Z - нужно добавить его, иначе браузер сочтет время местным
export function parseUtc(value: string): number {
  return Date.parse(/(Z|[+-]\d\d:\d\d)$/.test(value) ? value : `${value}Z`)
}

export const formatDate = (value: string) =>
  new Date(parseUtc(value)).toLocaleString('ru-RU', { dateStyle: 'short', timeStyle: 'short' })

export function formatDuration(ms: number): string {
  const total = Math.max(0, Math.floor(ms / 1000))
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(Math.floor(total / 3600))}:${pad(Math.floor((total % 3600) / 60))}:${pad(total % 60)}`
}

export const formatMoney = (value: number) => value.toLocaleString('ru-RU')

// Регистронезависимо, в том числе для кириллицы
export const matchesSearch = (name: string, search: string) =>
  name.toLocaleLowerCase('ru').includes(search.trim().toLocaleLowerCase('ru'))

export const compareNames = (a: string, b: string) => a.localeCompare(b, 'ru', { sensitivity: 'base' })

// Целое положительное число из поля ввода
// пустое поле - null,
// мусор - NaN
export function parsePrice(value: string): number | null {
  const text = value.trim()
  if (!text) return null
  const number = Number(text)
  return Number.isSafeInteger(number) && number > 0 ? number : NaN
}

export const errorMessage = (error: unknown) => (error instanceof Error ? error.message : String(error))
