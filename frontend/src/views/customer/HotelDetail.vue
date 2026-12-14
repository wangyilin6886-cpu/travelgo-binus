<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ArrowLeft, Calendar, Check, Location, StarFilled, User } from '@element-plus/icons-vue'
import CoverImage from '@/components/CoverImage.vue'
import NumberStepper from '@/components/NumberStepper.vue'
import PriceTag from '@/components/PriceTag.vue'
import { getHotel, getHotelRooms } from '@/api/catalog'
import { useCartStore } from '@/stores/cart'
import { addToTrip } from '@/utils/trip'
import { addDays, isPastDate, money, nights, plural, today } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const cart = useCartStore()

const hotel = ref(null)
const rooms = ref([])
const loading = ref(true)
const roomsLoading = ref(false)

const dates = ref([
  route.query.check_in || addDays(today(), 1),
  route.query.check_out || addDays(today(), 3),
])
const guests = ref(Number(route.query.guests) || 2)

const qty = ref({})

const nightCount = computed(() => (dates.value?.length === 2 ? nights(dates.value[0], dates.value[1]) : 0))
const datesValid = computed(() => nightCount.value >= 1 && nightCount.value <= 30)

const backLink = computed(() => ({
  path: '/hotels',
  query: {
    destination_id: hotel.value?.destination_id,
    check_in: dates.value[0],
    check_out: dates.value[1],
    rooms: route.query.rooms || 1,
    guests: guests.value,
  },
}))

onMounted(async () => {
  try {
    hotel.value = await getHotel(route.params.id)
  } finally {
    loading.value = false
  }
})

async function loadRooms() {
  if (!datesValid.value) {
    rooms.value = []
    return
  }
  roomsLoading.value = true
  try {
    rooms.value = await getHotelRooms(route.params.id, { check_in: dates.value[0], check_out: dates.value[1] })
    const wanted = Number(route.query.rooms) || 1
    qty.value = Object.fromEntries(rooms.value.map((r) => [r.room_type_id, Math.min(wanted, r.rooms_left)]))
  } catch {
    rooms.value = []
  } finally {
    roomsLoading.value = false
  }
}
watch(dates, loadRooms, { immediate: true })

const fits = (room) => room.capacity * (qty.value[room.room_type_id] || 0) >= guests.value

const inCart = (room) =>
  cart.hotels.some(
    (x) => x.room_type_id === room.room_type_id && x.check_in === dates.value[0] && x.check_out === dates.value[1],
  )

function add(room) {
  const n = qty.value[room.room_type_id]
  addToTrip(
    'hotels',
    {
      room_type_id: room.room_type_id,
      hotel_id: hotel.value.hotel_id,
      hotel_name: hotel.value.name,
      room_name: room.name,
      capacity: room.capacity,
      check_in: dates.value[0],
      check_out: dates.value[1],
      nights: nightCount.value,
      num_rooms: n,
      price_per_night: Number(room.price_per_night),
    },
    guests.value,
  )
}
</script>

<template>
  <div class="page">
    <div v-if="loading" class="skeleton hero-skeleton" />

    <template v-else-if="hotel">
      <RouterLink :to="backLink" class="back"><el-icon><ArrowLeft /></el-icon>Back to hotels in {{ hotel.city }}</RouterLink>

      <div class="hero">
        <CoverImage :src="hotel.image_url" :text="hotel.name" height="360px" />
        <div class="hero-shade" />
        <div class="hero-text">
          <span class="chip dark"><el-icon><Location /></el-icon>{{ hotel.city }}, {{ hotel.country }}</span>
          <h1>{{ hotel.name }}</h1>
          <div class="hero-meta">
            <span class="star-line">
              <el-icon v-for="i in hotel.star_rating" :key="i" class="star"><StarFilled /></el-icon>
            </span>
            <span>{{ hotel.address }}</span>
          </div>
        </div>
      </div>

      <div class="layout">
        <section class="about surface">
          <h3>About this hotel</h3>
          <p>{{ hotel.description || 'No description yet.' }}</p>
        </section>

        <aside class="stay surface">
          <h3>Your stay</h3>
          <span class="field-label"><el-icon><Calendar /></el-icon>Check-in → Check-out</span>
          <el-date-picker
            v-model="dates"
            type="daterange"
            range-separator="→"
            start-placeholder="Check-in"
            end-placeholder="Check-out"
            value-format="YYYY-MM-DD"
            format="ddd, DD MMM"
            :disabled-date="isPastDate"
            :clearable="false"
          />
          <div class="stay-row">
            <span>Nights</span>
            <strong>{{ nightCount }}</strong>
          </div>
          <div class="stay-row">
            <span>Guests</span>
            <NumberStepper v-model="guests" :min="1" :max="9" />
          </div>
          <el-alert v-if="!datesValid" type="warning" :closable="false" show-icon title="A hotel stay must be 1 to 30 nights" />
          <p class="muted note">Rooms you add go into <strong>My trip</strong>. Add flights or a tour too, then pay once.</p>
          <el-button v-if="cart.count" type="primary" round class="full" @click="router.push('/checkout')">
            Go to checkout ({{ cart.count }})
          </el-button>
        </aside>

        <section class="rooms">
          <div class="section-head">
            <div>
              <h2>Choose your <span class="accent">room</span></h2>
              <p>Prices and availability for {{ plural(nightCount, 'night') }}, {{ plural(guests, 'guest') }}</p>
            </div>
          </div>

          <template v-if="roomsLoading">
            <div v-for="i in 3" :key="i" class="skeleton room-skeleton" />
          </template>
          <template v-else-if="datesValid">
            <div v-for="r in rooms" :key="r.room_type_id" class="room surface" :class="{ 'sold-out': r.rooms_left === 0 }">
              <div class="room-main">
                <h4>{{ r.name }}</h4>
                <div class="room-tags">
                  <span class="chip"><el-icon><User /></el-icon>Sleeps {{ r.capacity }}</span>
                  <span v-if="r.rooms_left === 0" class="chip">Sold out</span>
                  <span v-else-if="r.rooms_left <= 2" class="chip red">Only {{ plural(r.rooms_left, 'room') }} left</span>
                  <span v-else class="chip blue">{{ r.rooms_left }} rooms left</span>
                </div>
              </div>

              <div class="room-price">
                <PriceTag :value="r.price_per_night" unit="/ night" />
                <span class="muted small">
                  {{ plural(nightCount, 'night') }} × {{ plural(qty[r.room_type_id] || 0, 'room') }} =
                  <strong class="price">{{ money(r.price_per_night * nightCount * (qty[r.room_type_id] || 0)) }}</strong>
                </span>
              </div>

              <div class="room-qty">
                <span class="muted small">Rooms</span>
                <NumberStepper
                  v-model="qty[r.room_type_id]"
                  :min="r.rooms_left ? 1 : 0"
                  :max="Math.min(r.rooms_left, 10)"
                />
              </div>

              <div class="room-action">
                <el-button v-if="r.rooms_left === 0" round disabled>Sold out</el-button>
                <el-button v-else-if="inCart(r)" round disabled :icon="Check">Added</el-button>
                <template v-else>
                  <el-button type="primary" round :disabled="!fits(r)" @click="add(r)">Add to trip</el-button>
                  <div v-if="!fits(r)" class="danger-text small">Not enough beds for {{ plural(guests, 'guest') }}</div>
                </template>
              </div>
            </div>
            <el-empty v-if="!rooms.length" description="This hotel has no rooms yet" />
          </template>
        </section>
      </div>
    </template>

    <el-empty v-else description="Hotel not found">
      <el-button round @click="router.push('/hotels')">Find hotels</el-button>
    </el-empty>
  </div>
</template>

<style scoped>
.hero-skeleton {
  height: 360px;
  border-radius: var(--tg-radius-lg);
}
.back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 14px;
  font-weight: 600;
}

.hero {
  position: relative;
  border-radius: var(--tg-radius-lg);
  overflow: hidden;
  margin-bottom: 24px;
}
.hero-shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(0deg, rgba(6, 22, 48, 0.8) 0%, rgba(6, 22, 48, 0) 60%);
}
.hero-text {
  position: absolute;
  left: 28px;
  right: 28px;
  bottom: 24px;
  color: #fff;
}
.hero-text h1 {
  margin: 10px 0 6px;
  font-size: 36px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.hero-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  opacity: 0.95;
}
.star-line {
  display: inline-flex;
  gap: 2px;
}
.star {
  color: #f5a623;
}

.layout {
  display: grid;
  grid-template-columns: 1fr 330px;
  grid-template-areas:
    'about stay'
    'rooms stay';
  gap: 20px;
  align-items: start;
}
.about {
  grid-area: about;
  padding: 20px 22px;
}
.about h3,
.stay h3 {
  margin: 0 0 8px;
  font-size: 17px;
}
.about p {
  margin: 0;
  line-height: 1.7;
  color: #475467;
}
.stay {
  grid-area: stay;
  position: sticky;
  top: calc(var(--tg-header-height) + 16px);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.stay :deep(.el-date-editor) {
  width: 100% !important;
}
.stay-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.note {
  margin: 4px 0 0;
}
.full {
  width: 100%;
}

.rooms {
  grid-area: rooms;
}
.room-skeleton {
  height: 96px;
  margin-bottom: 12px;
}
.room {
  display: grid;
  grid-template-columns: 1.4fr 1.2fr auto auto;
  align-items: center;
  gap: 18px;
  padding: 18px 20px;
  margin-bottom: 12px;
}
.room h4 {
  margin: 0 0 8px;
  font-size: 16px;
}
.room-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.room-price {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.room-qty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}
.room-action {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
  min-width: 130px;
}
.room.sold-out {
  opacity: 0.55;
}

@media (max-width: 900px) {
  .layout {
    grid-template-columns: 1fr;
    grid-template-areas:
      'about'
      'stay'
      'rooms';
  }
  .stay {
    position: static;
  }
  .room {
    grid-template-columns: 1fr 1fr;
  }
  .room-action {
    align-items: flex-start;
  }
  .hero-text h1 {
    font-size: 26px;
  }
}
</style>
