// =====================================================================
// api/bookings.js —— 客户的订单和评价接口（都需要登录）
// 每个函数对应开发文档第 8 节「客户：订单与评价」里的一个接口。
// 注释里写了请求参数和后端要返回的字段，写后端时按这里对齐。
// =====================================================================

import http from './http'

// 下单。POST /api/bookings
// 请求：{ flights: [{ flight_id }],
//         hotels: [{ room_type_id, check_in, check_out, num_rooms }],
//         packages: [{ schedule_id }],
//         travelers: [{ full_name, passport_no, date_of_birth }] }
//   前端不传价格和人数：价格由后端从数据库读，机票和套餐的人数 = travelers 的个数。
// 返回：201 + { booking_id, booking_code, status: 'pending', total_amount, created_at }
// 座位或房间不够时返回 409，detail 是触发器的报错（如 "Not enough seats left on this flight"）
export const createBooking = (body) => http.post('/bookings', body)

// 模拟付款。POST /api/bookings/{booking_id}/payments
// 请求：{ method: 'card' | 'ewallet' | 'transfer', result: 'success' | 'failed' }
//   result 是演示用的「模拟付款结果」，选 failed 就插入一条失败的付款记录。
// 返回：{ booking_id, booking_code, status, total_amount, created_at }
//   付款成功后 status 是 'confirmed'；失败时仍是 'pending'，可以再付。
// 订单不是 pending 时返回 409
export const payBooking = (id, method, result = 'success') =>
  http.post(`/bookings/${id}/payments`, { method, result })

// 取消订单（后端调用存储过程 sp_cancel_booking）。POST /api/bookings/{booking_id}/cancel
// 返回：204。不能取消时返回 409，detail 说明原因
export const cancelBooking = (id) => http.post(`/bookings/${id}/cancel`)

// 订单详情：本人或管理员可以看。GET /api/bookings/{booking_id}
// 返回：{ booking_id, booking_code, status, total_amount, created_at,
//          can_cancel,                         —— 后端算好：能不能显示「取消」按钮
//          flights:  [{ flight_id, flight_no, airline, origin, destination,
//                       depart_time, arrive_time, num_passengers, subtotal }],
//          hotels:   [{ hotel_id, hotel_name, room_type, check_in, check_out, num_rooms, subtotal }],
//          packages: [{ schedule_id, package_id, title, start_date, end_date, num_people, subtotal,
//                       can_review }],         —— 订单 completed 且这位客户还没评过这个套餐时为 true
//          travelers: [{ full_name, passport_no, date_of_birth }],
//          payments:  [{ payment_id, method, status, amount, paid_at }] }
// 不是本人的订单返回 404
export const getBooking = (id) => http.get(`/bookings/${id}`)

// 我的订单（报告 Q9），分页。GET /api/bookings/my?status&page&size
// 参数：status 可选（pending / confirmed / completed / cancelled），不传就是全部
// 返回：{ items: [{ booking_id, booking_code, created_at, status, total_amount,
//                   item_types: ['flight', 'hotel'], trip_start, trip_end, travelers }],
//          total, page, size }，新的订单在前
export const myBookings = (params) => http.get('/bookings/my', { params })

// 写评价。POST /api/reviews
// 请求：{ package_id, rating（1–5）, comment（可空，最多 1000 字） }
// 返回：201 + { review_id }
// 没有完成过这个套餐的行程返回 409（触发器检查），已经评过返回 409（UNIQUE 约束）
export const createReview = (data) => http.post('/reviews', data)
