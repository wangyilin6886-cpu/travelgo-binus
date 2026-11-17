// =====================================================================
// api/catalog.js —— 前台查询接口：目的地、航班、酒店、套餐（都不需要登录）
// 每个函数对应开发文档第 8 节「前台查询」里的一个接口。
// 注释里写了请求参数和后端要返回的字段，写后端时按这里对齐。
//
// 通用约定：
//   日期是 '2026-11-05'，时间是 '2026-11-05T08:00:00'（雅加达时间，不带时区）；金额是数字。
//   分页接口的返回格式：{ items: [...], total: 总条数, page: 第几页, size: 每页条数 }
// =====================================================================

import http from './http'

// ---------- 目的地、航空公司 ----------

// 全部目的地，给下拉框用。GET /api/destinations
// 返回：[{ destination_id, city, country, airport_code, description, image_url }]，按城市名排序
// 首页、搜索表单好几个地方同时要用，所以第一次请求后把结果（Promise）存起来，之后直接用同一份，
// 不重复请求。请求失败时清掉，下次再试。刷新页面后会重新请求，管理员新增的目的地这时就能看到。
let destinationsCache = null
export function getDestinations() {
  if (!destinationsCache) {
    destinationsCache = http.get('/destinations').catch((error) => {
      destinationsCache = null
      throw error
    })
  }
  return destinationsCache
}

// 热门目的地（报告 Q14）。GET /api/destinations/popular?limit=8
// 返回：[{ destination_id, city, country, description, image_url, bookings }]，bookings 是有效订单数
export const getPopularDestinations = (limit = 8) =>
  http.get('/destinations/popular', { params: { limit } })

// 全部航空公司。GET /api/airlines
// 返回：[{ airline_id, name, code }]
export const getAirlines = () => http.get('/airlines')

// ---------- 航班 ----------

// 搜索航班（报告 Q1）。GET /api/flights/search
// 参数：{ origin_id, dest_id, date: '2026-11-05', passengers }
//   开发文档里后端还支持 airline_ids、min_price、max_price、sort；
//   前端拿到当天全部结果后，在浏览器里筛选和排序（结果少，不用每次重新请求），所以只传这四个。
// 返回：[{ flight_id, airline, airline_code, flight_no, origin, destination,
//          depart_time, arrive_time, price, available_seats }]
//   airline 是航空公司全称，origin / destination 是机场代码（如 CGK、NRT）。
//   只返回启用中、还没起飞、剩余座位 >= passengers 的航班。
export const searchFlights = (params) => http.get('/flights/search', { params })

// 低价日历（报告 Q20）。GET /api/flights/calendar
// 参数：{ origin_id, dest_id, date, passengers }，和搜索航班一样
// 返回：连续 7 天 [{ day: '2026-12-14', min_price, flights }]
//   以 date 为中心（前 3 天 + 当天 + 后 3 天），但不早于今天；
//   min_price 是这天能订的航班里最低的每人票价，这天没有能订的航班时是 null，flights 为 0。
// silent: true：出错时不弹提示。日历只是辅助信息，失败了不显示就行，不用打扰用户（见 http.js）
export const getFlightCalendar = (params) => http.get('/flights/calendar', { params, silent: true })

// 特价机票（报告 Q21）。GET /api/flights/deals?origin_id=1&limit=6
// 返回：[{ flight_id, destination_id, city, country, airport_code, image_url, price, depart_time }]
//   从 origin_id 出发，每个目的地只取最便宜的一班，整体按价格从低到高。首页「Flight deals」用。
export const getFlightDeals = (originId, limit = 6) =>
  http.get('/flights/deals', { params: { origin_id: originId, limit }, silent: true })

// ---------- 酒店 ----------

// 搜索有空房的酒店（报告 Q2）。GET /api/hotels/search
// 参数：{ destination_id, check_in, check_out, rooms, guests, min_star（可选） }
//   guests 是开发文档里没有、前端补上的：每间住的人数 × rooms >= guests 的房型才算能住下。
// 返回：[{ hotel_id, name, address, star_rating, image_url, price_from, rooms_left }]
//   price_from：能住下、又有空房的房型里最低的每晚价格；rooms_left：这些房型在这几晚剩余间数之和。
export const searchHotels = (params) => http.get('/hotels/search', { params })

// 酒店详情。GET /api/hotels/{hotel_id}
// 返回：{ hotel_id, destination_id, city, country, name, address, star_rating, description, image_url }
export const getHotel = (id) => http.get(`/hotels/${id}`)

// 某家酒店每种房型在这几晚的剩余间数（报告 Q3）。GET /api/hotels/{hotel_id}/rooms?check_in&check_out
// 返回：[{ room_type_id, name, capacity, price_per_night, total_rooms, rooms_left }]，按价格从低到高
export const getHotelRooms = (id, params) => http.get(`/hotels/${id}/rooms`, { params })

// ---------- 套餐 ----------

// 套餐列表（报告 Q4），分页。GET /api/packages
// 参数：{ destination_id, min_price, max_price, min_days, max_days, sort, page, size }，除分页外都可选
//   sort：'rating'（评分高的在前，默认）、'price'（便宜的在前）、'sales'（卖得多的在前）
// 返回：{ items: [套餐卡片], total, page, size }
//   套餐卡片：{ package_id, title, description, city, country, duration_days, base_price,
//              image_url, avg_rating, review_count, people_sold }
//   只返回启用中的套餐。
export const getPackages = (params) => http.get('/packages', { params })

// 首页推荐套餐：按评分和销量取前几个。GET /api/packages/featured?limit=6
// 返回：[套餐卡片]，字段同上
export const getFeaturedPackages = (limit = 6) => http.get('/packages/featured', { params: { limit } })

// 套餐详情。GET /api/packages/{package_id}
// 返回：{ package_id, title, description, itinerary, duration_days, base_price, image_url,
//          destination_id, city, country, avg_rating, review_count, people_sold,
//          rating_counts: [{ rating: 5, count }, …, { rating: 1, count }],
//          schedules: [{ schedule_id, start_date, end_date, total_slots, available_slots }] }
//   itinerary 是多行文本，一天一行；schedules 只包含今天以后出发的各期，按日期排序（报告 Q5）。
//   people_sold 是售出人数；rating_counts 是评分分布，固定 5 项，从 5 星排到 1 星，没人打的星级是 0。
export const getPackage = (id) => http.get(`/packages/${id}`)

// 套餐的评价，分页。GET /api/packages/{package_id}/reviews?page&size
// 返回：{ items: [{ review_id, full_name, rating, comment, created_at }], total, page, size }，新的在前
export const getPackageReviews = (id, params) => http.get(`/packages/${id}/reviews`, { params })
