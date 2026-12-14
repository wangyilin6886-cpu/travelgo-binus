<script setup>
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Check, Close, Edit, Filter, Moon, MoonNight, Sunny, Sunrise } from '@element-plus/icons-vue'
import FlightSearchForm from '@/components/FlightSearchForm.vue'
import AirlineBadge from '@/components/AirlineBadge.vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import PriceTag from '@/components/PriceTag.vue'
import { getDestinations, getFlightCalendar, getFlightDeals, searchFlights } from '@/api/catalog'
import { useCartStore } from '@/stores/cart'
import { addToTrip } from '@/utils/trip'
import { clock, dayMonth, dayOffset, duration, money, plural, shortDate, weekday } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const cart = useCartStore()

const flights = ref([])
const loading = ref(false)
const searched = ref(false)
const editing = ref(false)
const destinations = ref([])
const calendar = ref([])
const popularRoutes = ref([])
const jakartaId = ref(null)
const showFilters = ref(false)
const calendarBox = ref(null)

const selectedAirlines = ref([])
const priceRange = ref([0, 0])
const timeSlots = ref([])
const sort = ref('price')

const SLOTS = [
  { value: 'night', label: 'Night', range: '00:00–06:00', icon: MoonNight, from: 0, to: 6 },
  { value: 'morning', label: 'Morning', range: '06:00–12:00', icon: Sunrise, from: 6, to: 12 },
  { value: 'afternoon', label: 'Afternoon', range: '12:00–18:00', icon: Sunny, from: 12, to: 18 },
  { value: 'evening', label: 'Evening', range: '18:00–24:00', icon: Moon, from: 18, to: 24 },
]

const hasQuery = computed(() => Boolean(route.query.origin_id && route.query.dest_id && route.query.date))
const passengers = computed(() => Number(route.query.passengers) || 1)

function placeLabel(id) {
  const d = destinations.value.find((x) => x.destination_id === Number(id))
  return d ? `${d.city} (${d.airport_code})` : '…'
}

const airlineOptions = computed(() => [...new Set(flights.value.map((f) => f.airline))])
const minPrice = computed(() => Math.min(...flights.value.map((f) => Number(f.price))))
const maxPrice = computed(() => Math.max(...flights.value.map((f) => Number(f.price))))

const visibleFlights = computed(() => {
  const list = flights.value.filter((f) => {
    const price = Number(f.price)
    const hour = Number(f.depart_time.slice(11, 13))
    if (selectedAirlines.value.length && !selectedAirlines.value.includes(f.airline)) return false
    if (price < priceRange.value[0] || price > priceRange.value[1]) return false
    if (timeSlots.value.length) {
      const inSlot = SLOTS.some((s) => timeSlots.value.includes(s.value) && hour >= s.from && hour < s.to)
      if (!inSlot) return false
    }
    return true
  })
  return list.sort((a, b) =>
    sort.value === 'price' ? a.price - b.price : a.depart_time.localeCompare(b.depart_time),
  )
})

const cheapestInCalendar = computed(() => {
  const prices = calendar.value.filter((d) => d.min_price !== null).map((d) => d.min_price)
  return prices.length ? Math.min(...prices) : null
})

async function loadCalendar() {
  const { origin_id, dest_id, date } = route.query
  calendar.value = await getFlightCalendar({ origin_id, dest_id, date, passengers: passengers.value }).catch(() => [])
  await nextTick()
  const box = calendarBox.value
  const active = box?.querySelector('.cal-day.active')
  if (box && active) box.scrollLeft = active.offsetLeft - (box.clientWidth - active.clientWidth) / 2
}

async function load() {
  if (route.path !== '/flights') return
  editing.value = false
  if (!hasQuery.value) {
    flights.value = []
    calendar.value = []
    searched.value = false
    return
  }
  loading.value = true
  loadCalendar()
  try {
    const { origin_id, dest_id, date } = route.query
    flights.value = await searchFlights({ origin_id, dest_id, date, passengers: passengers.value })
    resetFilters()
  } catch {
    flights.value = []
  } finally {
    loading.value = false
    searched.value = true
  }
}

function resetFilters() {
  selectedAirlines.value = []
  timeSlots.value = []
  priceRange.value = flights.value.length ? [minPrice.value, maxPrice.value] : [0, 0]
}

watch(() => route.query, load, { immediate: true })

onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
  const jakarta = destinations.value.find((d) => d.airport_code === 'CGK')
  if (jakarta) {
    jakartaId.value = jakarta.destination_id
    popularRoutes.value = await getFlightDeals(jakarta.destination_id, 6).catch(() => [])
  }
})

function pickDay(d) {
  if (d.day !== route.query.date) router.push({ path: '/flights', query: { ...route.query, date: d.day } })
}

function toggleSlot(value) {
  timeSlots.value = timeSlots.value.includes(value)
    ? timeSlots.value.filter((v) => v !== value)
    : [...timeSlots.value, value]
}

const routeLink = (d) => ({
  path: '/flights',
  query: { origin_id: jakartaId.value, dest_id: d.destination_id, date: d.depart_time.slice(0, 10), passengers: 1 },
})

const inCart = (f) => cart.flights.some((x) => x.flight_id === f.flight_id)

function select(f) {
  const { flight_id, airline, flight_no, origin, destination, depart_time, arrive_time } = f
  addToTrip(
    'flights',
    { flight_id, airline, flight_no, origin, destination, depart_time, arrive_time, price: Number(f.price) },
    passengers.value,
  )
}
</script>

<template>
  <div class="page">
    <div v-if="hasQuery && !editing" class="summary-bar surface">
      <span class="icon-circle"><el-icon><PlaneIcon class="east" /></el-icon></span>
      <div class="summary-text">
        <strong>{{ placeLabel(route.query.origin_id) }} <span class="accent">→</span> {{ placeLabel(route.query.dest_id) }}</strong>
        <span class="muted">{{ shortDate(route.query.date) }} · {{ plural(passengers, 'traveler') }} · One way</span>
      </div>
      <el-button round :icon="Edit" aria-label="Modify search" @click="editing = true">
        <span class="btn-text">Modify search</span>
      </el-button>
    </div>
    <div v-else class="search-box surface">
      <div class="search-box-head">
        <div>
          <h1 class="page-title">{{ hasQuery ? 'Change your search' : 'Find flights' }}</h1>
          <p class="muted">Direct flights from Jakarta and across Asia-Pacific</p>
        </div>
        <el-button v-if="hasQuery" circle :icon="Close" title="Close" aria-label="Close" @click="editing = false" />
      </div>
      <FlightSearchForm :initial="route.query" />
    </div>

    <section v-if="!hasQuery" class="popular">
      <div class="section-head">
        <div>
          <h2>Popular <span class="accent">routes</span></h2>
          <p>The cheapest upcoming flight from Jakarta on each route</p>
        </div>
      </div>
      <div class="route-grid">
        <RouterLink v-for="d in popularRoutes" :key="d.flight_id" :to="routeLink(d)" class="route-card surface">
          <span class="icon-circle"><el-icon><PlaneIcon class="east" /></el-icon></span>
          <div class="route-info">
            <strong>Jakarta → {{ d.city }}</strong>
            <span class="muted">{{ shortDate(d.depart_time) }} · {{ d.airport_code }}</span>
          </div>
          <PriceTag :value="d.price" prefix="from" size="sm" />
        </RouterLink>
      </div>
    </section>

    <template v-else>
      <div v-if="calendar.length" ref="calendarBox" class="calendar surface">
        <button
          v-for="d in calendar"
          :key="d.day"
          type="button"
          class="cal-day"
          :class="{
            active: d.day === route.query.date,
            cheapest: d.min_price !== null && d.min_price === cheapestInCalendar,
          }"
          :disabled="d.min_price === null && d.day !== route.query.date"
          @click="pickDay(d)"
        >
          <span class="cal-week">{{ weekday(d.day) }}</span>
          <span class="cal-date">{{ dayMonth(d.day) }}</span>
          <span class="cal-price">{{ d.min_price === null ? '—' : money(d.min_price) }}</span>
          <span v-if="d.min_price !== null && d.min_price === cheapestInCalendar" class="cal-flag">Lowest</span>
        </button>
      </div>

      <div class="layout">
        <aside class="filter-panel surface" :class="{ open: showFilters }">
          <div class="panel-head">
            <h3>Filters</h3>
            <el-button link type="primary" @click="resetFilters">Reset</el-button>
          </div>

          <h4>Airlines</h4>
          <el-checkbox-group v-model="selectedAirlines" class="vertical">
            <el-checkbox v-for="a in airlineOptions" :key="a" :value="a">{{ a }}</el-checkbox>
          </el-checkbox-group>
          <p v-if="!airlineOptions.length" class="muted">No airlines to filter</p>

          <h4>Price per person</h4>
          <template v-if="flights.length">
            <el-slider
              v-model="priceRange"
              range
              :min="minPrice"
              :max="maxPrice"
              :step="50000"
              :format-tooltip="money"
              :disabled="minPrice === maxPrice"
            />
            <div class="muted">{{ money(priceRange[0]) }} – {{ money(priceRange[1]) }}</div>
          </template>

          <h4>Departure time</h4>
          <div class="slots">
            <button
              v-for="s in SLOTS"
              :key="s.value"
              type="button"
              class="slot"
              :class="{ active: timeSlots.includes(s.value) }"
              @click="toggleSlot(s.value)"
            >
              <el-icon :size="18"><component :is="s.icon" /></el-icon>
              <strong>{{ s.label }}</strong>
              <span>{{ s.range }}</span>
            </button>
          </div>
        </aside>

        <div class="results">
          <div class="toolbar">
            <span class="muted">
              {{ plural(visibleFlights.length, 'flight') }} on {{ shortDate(route.query.date) }} for
              {{ plural(passengers, 'traveler') }}
            </span>
            <el-button round :icon="Filter" class="filter-toggle" @click="showFilters = !showFilters">
              {{ showFilters ? 'Hide filters' : 'Filters' }}
            </el-button>
            <div class="pill-tabs">
              <button type="button" :class="{ active: sort === 'price' }" @click="sort = 'price'">Cheapest</button>
              <button type="button" :class="{ active: sort === 'depart' }" @click="sort = 'depart'">Earliest</button>
            </div>
          </div>

          <template v-if="loading">
            <div v-for="i in 3" :key="i" class="skeleton flight-skeleton" />
          </template>

          <template v-else>
            <article v-for="f in visibleFlights" :key="f.flight_id" class="flight surface">
              <div class="carrier">
                <AirlineBadge :code="f.airline_code" />
                <div>
                  <strong>{{ f.airline }}</strong>
                  <div class="muted">{{ f.flight_no }}</div>
                </div>
              </div>

              <div class="times">
                <div class="point">
                  <div class="clock">{{ clock(f.depart_time) }}</div>
                  <div class="code">{{ f.origin }}</div>
                </div>
                <div class="line">
                  <span class="muted small">{{ duration(f.depart_time, f.arrive_time) }}</span>
                  <div class="track">
                    <span class="dot" />
                    <span class="bar" />
                    <el-icon class="plane"><PlaneIcon /></el-icon>
                    <span class="bar" />
                    <span class="dot" />
                  </div>
                  <span class="chip green">Direct</span>
                </div>
                <div class="point">
                  <div class="clock">
                    {{ clock(f.arrive_time) }}
                    <sup v-if="dayOffset(f.depart_time, f.arrive_time)" class="danger-text">
                      +{{ dayOffset(f.depart_time, f.arrive_time) }}
                    </sup>
                  </div>
                  <div class="code">{{ f.destination }}</div>
                </div>
              </div>

              <div class="buy">
                <span v-if="f.available_seats < 10" class="chip red">Only {{ plural(f.available_seats, 'seat') }} left</span>
                <span v-else class="muted small">{{ f.available_seats }} seats left</span>
                <PriceTag :value="f.price" unit="/ person" size="lg" />
                <span class="muted small">Total {{ money(f.price * passengers) }}</span>
                <el-button v-if="!inCart(f)" type="primary" round class="select-btn" @click="select(f)">Select</el-button>
                <el-button v-else round disabled :icon="Check" class="select-btn">Added</el-button>
              </div>
            </article>

            <div v-if="searched && !visibleFlights.length" class="surface empty-box">
              <el-empty
                :description="
                  flights.length
                    ? 'No flights match your filters'
                    : 'No flights on this day. Try another date from the calendar above.'
                "
              >
                <el-button v-if="flights.length" round @click="resetFilters">Clear filters</el-button>
              </el-empty>
            </div>
          </template>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.east {
  transform: rotate(90deg);
}

.search-box {
  padding: 18px;
  margin-bottom: 20px;
}
.search-box-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 14px;
}
.search-box-head p {
  margin: 0;
}

.popular {
  margin-top: 32px;
}
.route-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 14px;
}
.route-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  color: inherit;
  transition: transform 0.2s, box-shadow 0.2s;
}
.route-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--tg-shadow);
}
.route-info {
  flex: 1;
  display: flex;
  flex-direction: column;
}

.calendar {
  position: relative;
  display: grid;
  grid-template-columns: repeat(7, minmax(108px, 1fr));
  gap: 6px;
  padding: 8px;
  margin-bottom: 16px;
  overflow-x: auto;
}
.cal-day {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  padding: 10px 6px;
  border: 1px solid transparent;
  border-radius: 12px;
  background: transparent;
  color: var(--tg-text);
  cursor: pointer;
  transition: background 0.15s;
}
.cal-day:hover:not(:disabled) {
  background: #f4f7fb;
}
.cal-day:disabled {
  cursor: not-allowed;
  color: var(--tg-text-light);
}
.cal-week {
  font-size: 12px;
  color: var(--tg-text-secondary);
}
.cal-date {
  font-weight: 700;
}
.cal-price {
  font-size: 13px;
  font-weight: 700;
  color: var(--tg-accent);
}
.cal-day:disabled .cal-price {
  color: var(--tg-text-light);
}
.cal-day.active {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
}
.cal-day.cheapest .cal-price {
  color: var(--tg-success);
}
.cal-flag {
  position: absolute;
  top: -6px;
  right: 6px;
  padding: 0 6px;
  border-radius: 999px;
  background: var(--tg-success);
  color: #fff;
  font-size: 10px;
  font-weight: 700;
}

.layout {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 20px;
  align-items: start;
}
.slots {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.slot {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 10px 4px;
  border: 1px solid var(--tg-border);
  border-radius: 12px;
  background: #fff;
  color: var(--tg-text-secondary);
  cursor: pointer;
  transition: all 0.15s;
}
.slot strong {
  font-size: 13px;
  color: var(--tg-text);
}
.slot span {
  font-size: 11px;
}
.slot.active {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
  color: var(--tg-primary);
}

.results {
  min-height: 200px;
}
.flight-skeleton {
  height: 140px;
  margin-bottom: 14px;
}
.flight {
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 20px 22px;
  margin-bottom: 14px;
  transition: box-shadow 0.2s, border-color 0.2s;
}
.flight:hover {
  border-color: #cfdcf0;
  box-shadow: var(--tg-shadow);
}
.carrier {
  width: 190px;
  display: flex;
  align-items: center;
  gap: 12px;
}
.times {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 16px;
}
.point {
  text-align: center;
}
.clock {
  font-size: 24px;
  font-weight: 800;
  letter-spacing: -0.02em;
  font-variant-numeric: tabular-nums;
}
.code {
  font-size: 13px;
  font-weight: 600;
  color: var(--tg-text-secondary);
}
.line {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.track {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 6px;
}
.bar {
  flex: 1;
  height: 2px;
  background: repeating-linear-gradient(90deg, #c7d2e2 0 6px, transparent 6px 10px);
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  border: 2px solid var(--tg-primary);
}
.plane {
  color: var(--tg-primary);
  font-size: 18px;
  transform: rotate(90deg);
}
.buy {
  width: 210px;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  text-align: right;
}
.select-btn {
  margin-top: 6px;
  min-width: 110px;
}
.empty-box {
  padding: 8px 0;
}

@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
  }
  .filter-panel {
    position: static;
  }
  .flight {
    flex-direction: column;
    align-items: stretch;
    gap: 14px;
  }
  .carrier,
  .buy {
    width: auto;
  }
  .buy {
    align-items: flex-start;
    text-align: left;
  }
}
</style>
