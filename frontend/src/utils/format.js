// =====================================================================
// utils/format.js —— 金额、日期、时间的格式化工具
// 所有页面显示金额和时间都用这里的函数，保证全站格式一致：
//   金额显示成 Rp 8.500.000；时间后面标 WIB（数据库里存的都是雅加达时间）。
// =====================================================================

// dayjs：处理日期时间的小工具库，能解析 '2026-11-05T08:00:00' 这种字符串，再按需要的格式输出
import dayjs from 'dayjs'

// 印尼盾格式化器：id-ID 是印尼的地区格式（千位用点分隔），不显示小数
// 浏览器自带的 Intl.NumberFormat 会把 8500000 变成 "Rp 8.500.000"
const rupiah = new Intl.NumberFormat('id-ID', {
  style: 'currency',
  currency: 'IDR',
  maximumFractionDigits: 0,
})

// 金额：8500000 → Rp 8.500.000。后端返回的金额是数字；空值按 0 显示
export const money = (value) => rupiah.format(Number(value || 0))

// 只有数字、不带「Rp」的金额：8500000 → 8.500.000。
// PriceTag 组件要把「Rp」写小、数字写大，两部分分开排版，所以单独要一个只出数字的版本
const plainNumber = new Intl.NumberFormat('id-ID', { maximumFractionDigits: 0 })
export const amount = (value) => plainNumber.format(Number(value || 0))

// 日期：'2026-11-05' → 05 Nov 2026。空值显示一个横线
export const formatDate = (value) => (value ? dayjs(value).format('DD MMM YYYY') : '-')

// 日期加时间（不含年份），用于航班起降：'2026-11-05T08:00:00' → 05 Nov, 08:00 WIB
export const formatTime = (value) => (value ? dayjs(value).format('DD MMM, HH:mm') + ' WIB' : '-')

// 日期加时间（含年份），用于下单时间、付款时间：→ 05 Nov 2026, 08:00 WIB
export const formatDateTime = (value) =>
  value ? dayjs(value).format('DD MMM YYYY, HH:mm') + ' WIB' : '-'

// 只取时分，用于航班卡片上的大号起降时间：→ 08:00
export const clock = (value) => (value ? dayjs(value).format('HH:mm') : '-')

// 飞行时长：起飞到到达相差多少分钟，再换算成「7h 30m」
export const duration = (from, to) => {
  const minutes = dayjs(to).diff(dayjs(from), 'minute')
  return `${Math.floor(minutes / 60)}h ${minutes % 60}m`
}

// 到达是不是在起飞的第二天或更晚（夜航）：返回相差几天，0 表示同一天；卡片上显示成 +1
export const dayOffset = (from, to) => dayjs(to).startOf('day').diff(dayjs(from).startOf('day'), 'day')

// 住几晚：退房日期 - 入住日期，'2026-11-05' 到 '2026-11-10' 是 5 晚
export const nights = (checkIn, checkOut) => dayjs(checkOut).diff(dayjs(checkIn), 'day')

// 今天的日期字符串，格式和日期选择器、后端一致：'2026-10-24'
export const today = () => dayjs().format('YYYY-MM-DD')

// 在某个日期上加几天：addDays('2026-11-05', 4) → '2026-11-09'
export const addDays = (date, n) => dayjs(date).add(n, 'day').format('YYYY-MM-DD')

// 给日期选择器用：今天之前的日期不能选（订酒店、搜机票都不能选过去的日子）
// Element Plus 的 disabled-date 会把每一天传进来，返回 true 的那天会被灰掉
export const isPastDate = (date) => dayjs(date).isBefore(dayjs(), 'day')

// 给出生日期选择器用：今天及以后的日期不能选
export const isNotPastDate = (date) => !dayjs(date).isBefore(dayjs(), 'day')

// 产品类型的英文显示名：后端用 flight / hotel / package，界面上显示 Flight / Hotel / Package
export const ITEM_LABELS = { flight: 'Flight', hotel: 'Hotel', package: 'Package' }

// ---------- 下面是界面改版时加的几个小工具 ----------

// 带星期的短日期，用在搜索条、特价机票上：'2026-12-17' → Thu, 17 Dec
export const shortDate = (value) => (value ? dayjs(value).format('ddd, DD MMM') : '-')

// 日和月，低价日历每一格中间那行：'2026-12-17' → 17 Dec
export const dayMonth = (value) => (value ? dayjs(value).format('DD MMM') : '-')

// 星期几，低价日历每一格第一行：'2026-12-17' → Thu
export const weekday = (value) => (value ? dayjs(value).format('ddd') : '')

// 某天离今天多远，显示在搜索框日期下面的小字里：今天 → Today，明天 → Tomorrow，其余 → In 12 days
export function fromToday(value) {
  if (!value) return ''
  const days = dayjs(value).startOf('day').diff(dayjs().startOf('day'), 'day')
  if (days === 0) return 'Today'
  if (days === 1) return 'Tomorrow'
  return days > 1 ? `In ${days} days` : ''
}

// 英文单复数：plural(1, 'night') → '1 night'，plural(3, 'night') → '3 nights'
// 原来界面上写的是 night(s)，改版后用它显示得更自然
export const plural = (n, word) => `${n} ${word}${Number(n) === 1 ? '' : 's'}`

// 平均分对应的一句评语，和分数一起显示在评分徽章上（学携程的「4.9 超棒」）
export function ratingLabel(avg) {
  const score = Number(avg)
  if (score >= 4.5) return 'Excellent'
  if (score >= 4) return 'Very good'
  if (score >= 3.5) return 'Good'
  if (score >= 3) return 'Pleasant'
  return 'Fair'
}

// 名字的首字母，显示在圆形头像里：'Andi Wijaya' → AW，'Siti' → S
// split(/\s+/) 按空白切开；filter(Boolean) 去掉空字符串；只取前两个词的第一个字母
export const initials = (name) =>
  (name || '?')
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join('')
