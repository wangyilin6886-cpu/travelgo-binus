
import http from './http'

export const createBooking = (body) => http.post('/bookings', body)

export const payBooking = (id, method, result = 'success') =>
  http.post(`/bookings/${id}/payments`, { method, result })

export const cancelBooking = (id) => http.post(`/bookings/${id}/cancel`)

export const getBooking = (id) => http.get(`/bookings/${id}`)

export const myBookings = (params) => http.get('/bookings/my', { params })

export const createReview = (data) => http.post('/reviews', data)
