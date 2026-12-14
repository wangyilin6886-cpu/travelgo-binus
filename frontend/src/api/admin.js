
import http from './http'


export const getDashboard = () => http.get('/admin/dashboard')


export const adminDestinations = () => http.get('/admin/destinations')
export const createDestination = (data) => http.post('/admin/destinations', data)
export const updateDestination = (id, data) => http.put(`/admin/destinations/${id}`, data)
export const deleteDestination = (id) => http.delete(`/admin/destinations/${id}`)


export const adminAirlines = () => http.get('/admin/airlines')
export const createAirline = (data) => http.post('/admin/airlines', data)
export const updateAirline = (id, data) => http.put(`/admin/airlines/${id}`, data)
export const deleteAirline = (id) => http.delete(`/admin/airlines/${id}`)


export const adminFlights = (params) => http.get('/admin/flights', { params })
export const createFlight = (data) => http.post('/admin/flights', data)
export const updateFlight = (id, data) => http.put(`/admin/flights/${id}`, data)
export const setFlightStatus = (id, isActive) => http.patch(`/admin/flights/${id}/status`, { is_active: isActive })
export const deleteFlight = (id) => http.delete(`/admin/flights/${id}`)


export const adminHotels = () => http.get('/admin/hotels')
export const createHotel = (data) => http.post('/admin/hotels', data)
export const adminHotel = (id) => http.get(`/admin/hotels/${id}`)
export const updateHotel = (id, data) => http.put(`/admin/hotels/${id}`, data)
export const setHotelStatus = (id, isActive) => http.patch(`/admin/hotels/${id}/status`, { is_active: isActive })
export const createRoomType = (hotelId, data) => http.post(`/admin/hotels/${hotelId}/room-types`, data)
export const updateRoomType = (id, data) => http.put(`/admin/room-types/${id}`, data)
export const deleteRoomType = (id) => http.delete(`/admin/room-types/${id}`)


export const adminPackages = () => http.get('/admin/packages')
export const createPackage = (data) => http.post('/admin/packages', data)
export const adminPackage = (id) => http.get(`/admin/packages/${id}`)
export const updatePackage = (id, data) => http.put(`/admin/packages/${id}`, data)
export const setPackageStatus = (id, isActive) =>
  http.patch(`/admin/packages/${id}/status`, { is_active: isActive })
export const createSchedule = (packageId, data) => http.post(`/admin/packages/${packageId}/schedules`, data)
export const updateSchedule = (id, data) => http.put(`/admin/schedules/${id}`, data)
export const deleteSchedule = (id) => http.delete(`/admin/schedules/${id}`)

export const UPLOAD_URL = '/api/admin/uploads'


export const adminBookings = (params) => http.get('/admin/bookings', { params })
export const adminBooking = (id) => http.get(`/admin/bookings/${id}`)
export const setBookingStatus = (id, status) => http.patch(`/admin/bookings/${id}/status`, { status })

export async function downloadBookingsCsv(params) {
  const blob = await http.get('/admin/bookings/export.csv', { params, responseType: 'blob' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'bookings.csv'
  link.click()
  URL.revokeObjectURL(url)
}


export const adminUsers = (params) => http.get('/admin/users', { params })
export const adminUser = (id) => http.get(`/admin/users/${id}`)
export const setUserStatus = (id, isActive) => http.patch(`/admin/users/${id}/status`, { is_active: isActive })


export const adminReviews = (params) => http.get('/admin/reviews', { params })
export const deleteReview = (id) => http.delete(`/admin/reviews/${id}`)


export const reportMonthlyRevenue = (from, to) => http.get('/admin/reports/monthly-revenue', { params: { from, to } })
export const reportTopPackages = (limit = 5) => http.get('/admin/reports/top-packages', { params: { limit } })
export const reportTopDestinations = (limit = 5) => http.get('/admin/reports/top-destinations', { params: { limit } })
export const reportFlightLoad = (dateFrom, dateTo) =>
  http.get('/admin/reports/flight-load', { params: { date_from: dateFrom, date_to: dateTo } })
export const reportHotelOccupancy = (month) => http.get('/admin/reports/hotel-occupancy', { params: { month } })
export const reportTopCustomers = (limit = 10) => http.get('/admin/reports/top-customers', { params: { limit } })
