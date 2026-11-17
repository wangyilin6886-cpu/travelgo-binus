// =====================================================================
// stores/cart.js —— 购物车（页面上叫 "My trip"，Pinia store）
// 客户在搜索页、详情页选中的机票、酒店房型、套餐出发日期先放在这里，结账时一次下单。
// 购物车存进 localStorage，刷新页面不会丢。
//
// 购物车有一个统一的人数 people：一个订单里的旅客走完全部行程，
// 所以机票的乘客数、套餐的人数都等于 people，酒店房间也要住得下 people 个人。
// 人数不同的项目不能放进同一个购物车（加的时候由 utils/trip.js 提示）。
//
// 购物车里的价格只用来预览总价；下单时不发给后端，真正的价格由后端从数据库读。
// =====================================================================

import { defineStore } from 'pinia'

// localStorage 里保存购物车用的键名
const KEY = 'cart'

// 空购物车的样子：人数 0，三种项目都是空数组
const empty = () => ({ people: 0, flights: [], hotels: [], packages: [] })

// 从 localStorage 读出上次的购物车；没有或内容坏了就用空购物车
function savedCart() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || 'null') ?? empty()
  } catch {
    return empty()
  }
}

export const useCartStore = defineStore('cart', {
  // 购物车里每种项目保存的字段（除了提交给后端的编号，其余都是给页面显示用的）：
  //   flights:  { flight_id, airline, flight_no, origin, destination, depart_time, arrive_time, price }
  //   hotels:   { room_type_id, hotel_id, hotel_name, room_name, capacity, check_in, check_out, nights,
  //               num_rooms, price_per_night }
  //   packages: { schedule_id, package_id, title, city, start_date, end_date, price }
  state: savedCart,

  getters: {
    // 一共几项，导航栏的购物车角标显示这个数
    count: (s) => s.flights.length + s.hotels.length + s.packages.length,

    // 预估总价：机票和套餐 = 每人价格 × 人数；酒店 = 每晚价格 × 晚数 × 间数
    estimate: (s) =>
      s.flights.reduce((sum, f) => sum + f.price * s.people, 0) +
      s.hotels.reduce((sum, h) => sum + h.price_per_night * h.nights * h.num_rooms, 0) +
      s.packages.reduce((sum, p) => sum + p.price * s.people, 0),
  },

  actions: {
    // 购物车能不能用这个人数：购物车是空的（还没定人数），或者人数和购物车一致
    canUsePeople(n) {
      return this.count === 0 || this.people === n
    },

    // 加入一项。kind 是 'flights' / 'hotels' / 'packages'，item 是上面说的字段，people 是这一项的人数。
    // 返回 true 表示加进去了；返回 false 表示没加（人数对不上，或者同一个航班 / 同一期已经在购物车里）
    add(kind, item, people) {
      if (!this.canUsePeople(people)) return false
      if (this.has(kind, item)) return false
      this.people = people
      this[kind].push(item)
      this.save()
      return true
    },

    // 是不是已经在购物车里：航班看 flight_id，套餐看 schedule_id，
    // 酒店看「同一房型、同样的入住和退房日期」
    has(kind, item) {
      if (kind === 'flights') return this.flights.some((x) => x.flight_id === item.flight_id)
      if (kind === 'packages') return this.packages.some((x) => x.schedule_id === item.schedule_id)
      return this.hotels.some(
        (x) => x.room_type_id === item.room_type_id && x.check_in === item.check_in && x.check_out === item.check_out,
      )
    },

    // 删除某种项目里的第 index 个；删空了就把人数清零，下次可以按新人数重新开始
    remove(kind, index) {
      this[kind].splice(index, 1)
      if (this.count === 0) this.people = 0
      this.save()
    },

    // 生成下单请求的内容（api/bookings.js 的 createBooking）：只取后端需要的编号、日期、间数，不带价格
    toRequest(travelers) {
      return {
        flights: this.flights.map((f) => ({ flight_id: f.flight_id })),
        hotels: this.hotels.map(({ room_type_id, check_in, check_out, num_rooms }) => ({
          room_type_id,
          check_in,
          check_out,
          num_rooms,
        })),
        packages: this.packages.map((p) => ({ schedule_id: p.schedule_id })),
        travelers,
      }
    },

    // 清空购物车（下单成功后、或客户选择按新人数重新开始时）
    clear() {
      Object.assign(this, empty())
      this.save()
    },

    // 把当前购物车存进 localStorage
    save() {
      localStorage.setItem(KEY, JSON.stringify(this.$state))
    },
  },
})
