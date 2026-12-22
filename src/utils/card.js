/** Helpers for the "Add New Card" form (formatting + basic validation). */

export const digitsOnly = (v) => v.replace(/\D/g, '')

export function detectBrand(number) {
  const d = digitsOnly(number)
  if (/^4/.test(d)) return 'visa'
  if (/^(5[1-5]|2[2-7])/.test(d)) return 'mastercard'
  if (/^3[47]/.test(d)) return 'amex'
  return null
}

export const maxCardLength = (brand) => (brand === 'amex' ? 15 : 16)

/** "1524956214121512" -> "1524 9562 1412 1512" (Amex: 4-6-5). */
export function formatCardNumber(value) {
  const brand = detectBrand(value)
  const d = digitsOnly(value).slice(0, maxCardLength(brand))
  if (brand === 'amex') return [d.slice(0, 4), d.slice(4, 10), d.slice(10)].filter(Boolean).join(' ')
  return d.replace(/(.{4})/g, '$1 ').trim()
}

/** "0924" -> "09/24" */
export function formatExpiry(value) {
  const d = digitsOnly(value).slice(0, 4)
  return d.length >= 3 ? `${d.slice(0, 2)}/${d.slice(2)}` : d
}

export function isExpiryValid(value) {
  const m = /^(\d{2})\/(\d{2})$/.exec(value)
  if (!m) return false
  const month = Number(m[1])
  const year = 2000 + Number(m[2])
  if (month < 1 || month > 12) return false
  const now = new Date()
  return year > now.getFullYear() || (year === now.getFullYear() && month >= now.getMonth() + 1)
}
