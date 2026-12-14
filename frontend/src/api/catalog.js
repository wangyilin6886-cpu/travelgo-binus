
import http from './http'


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

export const getPopularDestinations = (limit = 8) =>
  http.get('/destinations/popular', { params: { limit } })

export const getAirlines = () => http.get('/airlines')


export const searchFlights = (params) => http.get('/flights/search', { params })

export const getFlightCalendar = (params) => http.get('/flights/calendar', { params, silent: true })

export const getFlightDeals = (originId, limit = 6) =>
  http.get('/flights/deals', { params: { origin_id: originId, limit }, silent: true })


export const searchHotels = (params) => http.get('/hotels/search', { params })

export const getHotel = (id) => http.get(`/hotels/${id}`)

export const getHotelRooms = (id, params) => http.get(`/hotels/${id}/rooms`, { params })


export const getPackages = (params) => http.get('/packages', { params })

export const getFeaturedPackages = (limit = 6) => http.get('/packages/featured', { params: { limit } })

export const getPackage = (id) => http.get(`/packages/${id}`)

export const getPackageReviews = (id, params) => http.get(`/packages/${id}/reviews`, { params })
