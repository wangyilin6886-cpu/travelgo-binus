
import dayjs from 'dayjs'

const rupiah = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

export const money = (value) => rupiah.format(Number(value || 0))

const plainNumber = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 })
export const amount = (value) => plainNumber.format(Number(value || 0))

export const formatDate = (value) => (value ? dayjs(value).format('DD MMM YYYY') : '-')

export const formatTime = (value) => (value ? dayjs(value).format('DD MMM, HH:mm') + ' WIB' : '-')

export const formatDateTime = (value) =>
  value ? dayjs(value).format('DD MMM YYYY, HH:mm') + ' WIB' : '-'

export const clock = (value) => (value ? dayjs(value).format('HH:mm') : '-')

export const duration = (from, to) => {
  const minutes = dayjs(to).diff(dayjs(from), 'minute')
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}

export const dayOffset = (from, to) => dayjs(to).startOf('day').diff(dayjs(from).startOf('day'), 'day')

export const nights = (checkIn, checkOut) => dayjs(checkOut).diff(dayjs(checkIn), 'day')

export const today = () => dayjs().format('YYYY-MM-DD')

export const addDays = (date, n) => dayjs(date).add(n, 'day').format('YYYY-MM-DD')

export const isPastDate = (date) => dayjs(date).isBefore(dayjs(), 'day')

export const isNotPastDate = (date) => !dayjs(date).isBefore(dayjs(), 'day')

export const ITEM_LABELS = { flight: 'Flight', hotel: 'Hotel', package: 'Package' }


export const shortDate = (value) => (value ? dayjs(value).format('ddd, DD MMM') : '-')

export const dayMonth = (value) => (value ? dayjs(value).format('DD MMM') : '-')

export const weekday = (value) => (value ? dayjs(value).format('ddd') : '')

export function fromToday(value) {
  if (!value) return ''
  const days = dayjs(value).startOf('day').diff(dayjs().startOf('day'), 'day')
  if (days === 0) return 'Today'
  if (days === 1) return 'Tomorrow'
  return days > 1 ? `In ${days} days` : ''
}

export const plural = (n, word) => `${n} ${word}${Number(n) === 1 ? '' : 's'}`

export function ratingLabel(avg) {
  const score = Number(avg)
  if (score >= 4.5) return 'Excellent'
  if (score >= 4) return 'Very good'
  if (score >= 3.5) return 'Good'
  if (score >= 3) return 'Pleasant'
  return 'Fair'
}

export const initials = (name) =>
  (name || '?')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join('')
