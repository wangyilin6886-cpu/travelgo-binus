
import { defineStore } from 'pinia'

const KEY = 'cart'

const empty = () => ({ people: 0, flights: [], hotels: [], packages: [] })

function savedCart() {
  try {
    return JSON.parse(localStorage.getItem(KEY) || 'null') ?? empty()
  } catch {
    return empty()
  }
}

export const useCartStore = defineStore('cart', {
  state: savedCart,

  getters: {
    count: (s) => s.flights.length + s.hotels.length + s.packages.length,

    estimate: (s) =>
      s.flights.reduce((sum, f) => sum + f.price * s.people, 0) +
      s.hotels.reduce((sum, h) => sum + h.price_per_night * h.nights * h.num_rooms, 0) +
      s.packages.reduce((sum, p) => sum + p.price * s.people, 0),
  },

  actions: {
    canUsePeople(n) {
      return this.count === 0 || this.people === n
    },

    add(kind, item, people) {
      if (!this.canUsePeople(people)) return false
      if (this.has(kind, item)) return false
      this.people = people
      this[kind].push(item)
      this.save()
      return true
    },

    has(kind, item) {
      if (kind === 'flights') return this.flights.some((x) => x.flight_id === item.flight_id)
      if (kind === 'packages') return this.packages.some((x) => x.schedule_id === item.schedule_id)
      return this.hotels.some(
        (x) => x.room_type_id === item.room_type_id && x.check_in === item.check_in && x.check_out === item.check_out,
      )
    },

    remove(kind, index) {
      this[kind].splice(index, 1)
      if (this.count === 0) this.people = 0
      this.save()
    },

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

    clear() {
      Object.assign(this, empty())
      this.save()
    },

    save() {
      localStorage.setItem(KEY, JSON.stringify(this.$state))
    },
  },
})
