// =====================================================================
// utils/brand.js —— 全站共用的品牌素材：大图、「为什么选 TravelGo」的四条卖点
// 首页、登录页、注册页都要用，放在一处：以后换图、改文案只改这里。
// =====================================================================

import { CircleCheck, DataLine, Timer, RefreshLeft } from '@element-plus/icons-vue'

// 首页顶部、登录页和注册页左侧的大图。
// 目前只有一张图（雅加达），所有地方先用它；其余图片到了以后，换成最好看的那张（比如巴厘岛）即可。
// 地址以 /static 开头：开发时 Vite 把它转发给 8000 端口的后端，后端从 backend/static/ 目录里取文件
export const HERO_IMAGE = '/static/images/dest-01-jakarta.jpg'

// 四条卖点。每一条都对应系统里真实存在的规则，不是空话——答辩时可以顺着讲到数据库：
//   Instant confirmation      付款成功后，触发器 trg_payments_after_insert 马上把订单改成 confirmed
//   Real-time availability    下单时，触发器用 SELECT … FOR UPDATE 锁住航班/房型再检查剩余，不会超卖
//   Seats held for 30 minutes 事件 ev_cancel_unpaid_bookings 每 5 分钟取消下单超过 30 分钟还没付款的订单
//   Cancel before you go      存储过程 sp_cancel_booking：客户在第一项行程开始之前可以自己取消
// icon 存的是图标组件本身，页面里用 <component :is="perk.icon" /> 显示
export const PERKS = [
  {
    icon: CircleCheck,
    title: 'Instant confirmation',
    text: 'Your booking is confirmed the moment your payment goes through.',
  },
  {
    icon: DataLine,
    title: 'Real-time availability',
    text: 'Seats, rooms and tour slots are checked live, so what you book is really yours.',
  },
  {
    icon: Timer,
    title: 'Seats held for 30 minutes',
    text: 'Pay within 30 minutes of booking and your seats and rooms are kept for you.',
  },
  {
    icon: RefreshLeft,
    title: 'Cancel before you go',
    text: 'Plans changed? Cancel your booking any time before your trip starts.',
  },
]
