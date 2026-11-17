// =====================================================================
// api/admin.js —— 后台接口（全部要求管理员登录）
// 每个函数对应开发文档第 8 节「后台」里的一个接口，路径都以 /api/admin 开头。
// 注释里写了请求参数和后端要返回的字段，写后端时按这里对齐。
//
// 通用约定：
//   分页接口的返回格式：{ items: [...], total, page, size }
//   新增成功返回 201 + 新建的那一行；修改成功返回修改后的那一行；删除、改状态成功返回 204。
//   被别的数据引用、删不掉时返回 409（MySQL 1451），http.js 会把 detail 弹出来。
// =====================================================================

import http from './http'

// ---------- Dashboard ----------

// Dashboard 需要的全部数据，一次取回。GET /api/admin/dashboard
// 返回：{
//   cards: { bookings_today, revenue_this_month, customers, pending_bookings },        —— 报告 Q17
//   monthly_revenue: [{ month: '2026-01', flights, hotels, packages, total }],         —— 最近 12 个月，Q12
//   revenue_mix: { flights, hotels, packages },                                         —— 这 12 个月三种产品的收入合计
//   latest_bookings: [{ booking_id, booking_code, customer_name, status, total_amount, created_at }],  —— 最新 5 单
//   low_stock: [{ kind: 'flight' | 'package', ref_id, item, left_count }]               —— Q18；ref_id 是航班编号或套餐编号
// }
export const getDashboard = () => http.get('/admin/dashboard')

// ---------- 目的地 ----------

// 列表。GET /api/admin/destinations → [{ destination_id, city, country, airport_code, description, image_url }]
export const adminDestinations = () => http.get('/admin/destinations')
// 新增。POST，请求 { city, country, airport_code, description, image_url }
export const createDestination = (data) => http.post('/admin/destinations', data)
// 修改。PUT /api/admin/destinations/{id}，请求同上
export const updateDestination = (id, data) => http.put(`/admin/destinations/${id}`, data)
// 删除。DELETE；还有航班、酒店或套餐在用时返回 409
export const deleteDestination = (id) => http.delete(`/admin/destinations/${id}`)

// ---------- 航空公司（航班管理里的第二个标签页） ----------

// 列表。GET /api/admin/airlines → [{ airline_id, name, code, flight_count }]
export const adminAirlines = () => http.get('/admin/airlines')
// 新增。POST，请求 { name, code }
export const createAirline = (data) => http.post('/admin/airlines', data)
// 修改。PUT /api/admin/airlines/{id}
export const updateAirline = (id, data) => http.put(`/admin/airlines/${id}`, data)
// 删除。还有航班时返回 409
export const deleteAirline = (id) => http.delete(`/admin/airlines/${id}`)

// ---------- 航班 ----------

// 列表，分页。GET /api/admin/flights?flight_no&airline_id&date&page&size
//   flight_no 模糊匹配；date 是起飞日期 '2026-11-05'；都可选
// 返回：{ items: [{ flight_id, airline_id, airline_code, flight_no, origin_id, dest_id, origin, destination,
//                   depart_time, arrive_time, price, total_seats, available_seats, seats_sold, is_active }],
//          total, page, size }，按起飞时间排序
export const adminFlights = (params) => http.get('/admin/flights', { params })
// 新增。POST，请求 { airline_id, flight_no, origin_id, dest_id, depart_time, arrive_time, price, total_seats }
export const createFlight = (data) => http.post('/admin/flights', data)
// 修改。PUT /api/admin/flights/{id}，请求同上；改 total_seats 时触发器会调整剩余座位
export const updateFlight = (id, data) => http.put(`/admin/flights/${id}`, data)
// 停用或启用。PATCH /api/admin/flights/{id}/status，请求 { is_active }
export const setFlightStatus = (id, isActive) => http.patch(`/admin/flights/${id}/status`, { is_active: isActive })
// 删除。有订单时返回 409，应改用停用
export const deleteFlight = (id) => http.delete(`/admin/flights/${id}`)

// ---------- 酒店和房型 ----------

// 列表。GET /api/admin/hotels → [{ hotel_id, name, destination_id, city, star_rating, room_type_count, is_active }]
export const adminHotels = () => http.get('/admin/hotels')
// 新增。POST，请求 { destination_id, name, address, star_rating, description, image_url }
export const createHotel = (data) => http.post('/admin/hotels', data)
// 详情（含房型）。GET /api/admin/hotels/{id}
// 返回：{ hotel_id, destination_id, name, address, star_rating, description, image_url, is_active,
//          room_types: [{ room_type_id, name, capacity, price_per_night, total_rooms }] }
export const adminHotel = (id) => http.get(`/admin/hotels/${id}`)
// 修改。PUT /api/admin/hotels/{id}，请求同新增
export const updateHotel = (id, data) => http.put(`/admin/hotels/${id}`, data)
// 停用或启用。PATCH /api/admin/hotels/{id}/status，请求 { is_active }
export const setHotelStatus = (id, isActive) => http.patch(`/admin/hotels/${id}/status`, { is_active: isActive })
// 新增房型。POST /api/admin/hotels/{id}/room-types，请求 { name, capacity, price_per_night, total_rooms }
export const createRoomType = (hotelId, data) => http.post(`/admin/hotels/${hotelId}/room-types`, data)
// 修改房型。PUT /api/admin/room-types/{id}
export const updateRoomType = (id, data) => http.put(`/admin/room-types/${id}`, data)
// 删除房型。被订过时返回 409
export const deleteRoomType = (id) => http.delete(`/admin/room-types/${id}`)

// ---------- 套餐和出发日期 ----------

// 列表。GET /api/admin/packages
// 返回：[{ package_id, title, destination_id, city, duration_days, base_price, image_url, schedule_count, is_active }]
export const adminPackages = () => http.get('/admin/packages')
// 新增。POST，请求 { destination_id, title, description, itinerary, duration_days, base_price, image_url }
export const createPackage = (data) => http.post('/admin/packages', data)
// 详情（含出发日期）。GET /api/admin/packages/{id}
// 返回：{ package_id, destination_id, title, description, itinerary, duration_days, base_price, image_url, is_active,
//          schedules: [{ schedule_id, start_date, end_date, total_slots, available_slots }] }   —— 包括已经出发的
export const adminPackage = (id) => http.get(`/admin/packages/${id}`)
// 修改。PUT /api/admin/packages/{id}，请求同新增
export const updatePackage = (id, data) => http.put(`/admin/packages/${id}`, data)
// 停用或启用。PATCH /api/admin/packages/{id}/status，请求 { is_active }
export const setPackageStatus = (id, isActive) =>
  http.patch(`/admin/packages/${id}/status`, { is_active: isActive })
// 新增出发日期。POST /api/admin/packages/{id}/schedules，请求 { start_date, end_date, total_slots }
export const createSchedule = (packageId, data) => http.post(`/admin/packages/${packageId}/schedules`, data)
// 修改出发日期。PUT /api/admin/schedules/{id}；总名额改得比已售还少时返回 400（CHECK 约束）
export const updateSchedule = (id, data) => http.put(`/admin/schedules/${id}`, data)
// 删除出发日期。被订过时返回 409
export const deleteSchedule = (id) => http.delete(`/admin/schedules/${id}`)

// 上传图片的地址。后台页面用 Element Plus 的 el-upload 组件直接往这个地址传文件（见 components/ImageUpload.vue），
// 所以这里不是函数，只导出地址。POST /api/admin/uploads，multipart，字段名 file，2 MB 以内，jpg / png / webp
// 返回：{ url: '/static/uploads/<uuid>.jpg' }
export const UPLOAD_URL = '/api/admin/uploads'

// ---------- 订单 ----------

// 列表，分页。GET /api/admin/bookings?status&date_from&date_to&q&page&size
//   date_from / date_to 按下单日期筛选；q 搜订单号或客户名；都可选
// 返回：{ items: [{ booking_id, booking_code, customer_name, customer_email, created_at, status,
//                   total_amount, item_types: ['flight', 'hotel'] }], total, page, size }，新的在前
export const adminBookings = (params) => http.get('/admin/bookings', { params })
// 详情。GET /api/admin/bookings/{id}
// 返回：和客户的订单详情（api/bookings.js 的 getBooking）字段相同，
//       再加 customer: { user_id, full_name, email, phone }
export const adminBooking = (id) => http.get(`/admin/bookings/${id}`)
// 改状态。PATCH /api/admin/bookings/{id}/status，请求 { status: 'confirmed' | 'completed' }
//   取消不走这里，走客户也用的 cancel 接口（api/bookings.js 的 cancelBooking），管理员不受行程开始的限制
export const setBookingStatus = (id, status) => http.patch(`/admin/bookings/${id}/status`, { status })

// 按当前筛选条件导出 CSV。GET /api/admin/bookings/export.csv?status&date_from&date_to&q
// 导出接口也要带令牌，普通的 <a href> 链接带不了，所以用 http 取回文件内容（blob），
// 再在浏览器里临时生成一个下载链接，模拟点击它来保存文件。
export async function downloadBookingsCsv(params) {
  const blob = await http.get('/admin/bookings/export.csv', { params, responseType: 'blob' })
  const url = URL.createObjectURL(blob)       // 给这段文件内容生成一个临时地址
  const link = document.createElement('a')
  link.href = url
  link.download = 'bookings.csv'             // 下载时的文件名
  link.click()
  URL.revokeObjectURL(url)                    // 用完释放临时地址
}

// ---------- 用户 ----------

// 列表，分页。GET /api/admin/users?q&page&size；q 搜姓名或邮箱
// 返回：{ items: [{ user_id, full_name, email, phone, role, is_active, created_at, booking_count }], total, page, size }
export const adminUsers = (params) => http.get('/admin/users', { params })
// 详情和订单历史。GET /api/admin/users/{id}
// 返回：{ user_id, full_name, email, phone, role, is_active, created_at,
//          bookings: [{ booking_id, booking_code, created_at, status, total_amount }] }
export const adminUser = (id) => http.get(`/admin/users/${id}`)
// 停用或启用。PATCH /api/admin/users/{id}/status，请求 { is_active }；不能停用自己（后端返回 400）
export const setUserStatus = (id, isActive) => http.patch(`/admin/users/${id}/status`, { is_active: isActive })

// ---------- 评价 ----------

// 列表，分页。GET /api/admin/reviews?package_id&rating&page&size
// 返回：{ items: [{ review_id, package_id, package_title, user_id, full_name, rating, comment, created_at }],
//          total, page, size }，新的在前
export const adminReviews = (params) => http.get('/admin/reviews', { params })
// 删除评价。DELETE /api/admin/reviews/{id}
export const deleteReview = (id) => http.delete(`/admin/reviews/${id}`)

// ---------- 报表（开发文档第 10 节的查询） ----------

// 按产品类型的月收入（Q12）。GET /api/admin/reports/monthly-revenue?from=2026-01&to=2026-12
// 返回：[{ month, flights, hotels, packages, total }]
export const reportMonthlyRevenue = (from, to) => http.get('/admin/reports/monthly-revenue', { params: { from, to } })
// 畅销套餐（Q13）。GET /api/admin/reports/top-packages?limit=5
// 返回：[{ package_id, title, city, people_sold, revenue, avg_rating }]
export const reportTopPackages = (limit = 5) => http.get('/admin/reports/top-packages', { params: { limit } })
// 热门目的地（Q14）。GET /api/admin/reports/top-destinations?limit=5
// 返回：[{ destination_id, city, country, bookings }]
export const reportTopDestinations = (limit = 5) => http.get('/admin/reports/top-destinations', { params: { limit } })
// 航班满座率（Q15）。GET /api/admin/reports/flight-load?date_from&date_to
// 返回：[{ flight_id, flight_no, origin, destination, depart_time, total_seats, seats_sold, load_factor_pct }]
export const reportFlightLoad = (dateFrom, dateTo) =>
  http.get('/admin/reports/flight-load', { params: { date_from: dateFrom, date_to: dateTo } })
// 酒店月入住率（Q16）。GET /api/admin/reports/hotel-occupancy?month=2026-07
// 返回：[{ hotel_id, name, room_nights_available, room_nights_sold, occupancy_pct }]
export const reportHotelOccupancy = (month) => http.get('/admin/reports/hotel-occupancy', { params: { month } })
// 客户消费排行（Q19）。GET /api/admin/reports/top-customers?limit=10
// 返回：[{ user_id, full_name, bookings, spent, spend_rank }]
export const reportTopCustomers = (limit = 10) => http.get('/admin/reports/top-customers', { params: { limit } })
