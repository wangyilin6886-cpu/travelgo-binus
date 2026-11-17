<!--
  HotelDetail.vue —— 酒店详情页（地址 /hotels/1?check_in=...&check_out=...&rooms=1&guests=2）
  上面是大图，酒店名称、星级、地址压在图上；
  下面两栏：
    左边：酒店介绍；房型卡片——每种房型显示可住人数、在所选日期还剩几间（报告 Q3）、每晚价格，
      可以加减房间数，小计 = 晚数 × 每晚价格 × 房间数；剩余为 0 的房型变灰不能订；
      房间住不下全部客人时提示，不能加入行程；
    右边：「Your stay」卡片，滚动时一直在：改入住退房日期、客人数；购物车里有东西时显示去结账的按钮。
  窄屏时 Your stay 卡片排在介绍和房型之间（先改日期，再选房）。
-->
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

const hotel = ref(null)        // 酒店信息
const rooms = ref([])          // 房型和剩余间数
const loading = ref(true)
const roomsLoading = ref(false)

// 日期和客人数：先取地址参数，没有的话默认明天入住、住两晚、2 位客人
const dates = ref([
  route.query.check_in || addDays(today(), 1),
  route.query.check_out || addDays(today(), 3),
])
const guests = ref(Number(route.query.guests) || 2)

// 每种房型选了几间：{ 房型编号: 间数 }
const qty = ref({})

const nightCount = computed(() => (dates.value?.length === 2 ? nights(dates.value[0], dates.value[1]) : 0))
// 日期是否有效：至少 1 晚、最多 30 晚
const datesValid = computed(() => nightCount.value >= 1 && nightCount.value <= 30)

// 「Back to hotels」链接：回到这个城市的搜索结果，日期和人数也带回去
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

// 加载酒店信息（只需要一次）
onMounted(async () => {
  try {
    hotel.value = await getHotel(route.params.id)
  } finally {
    loading.value = false
  }
})

// 加载房型和剩余间数：日期一变就重新加载
async function loadRooms() {
  if (!datesValid.value) {
    rooms.value = []
    return
  }
  roomsLoading.value = true
  try {
    rooms.value = await getHotelRooms(route.params.id, { check_in: dates.value[0], check_out: dates.value[1] })
    // 每种房型默认选：地址里的房间数（不超过剩余间数），剩余为 0 的就是 0
    const wanted = Number(route.query.rooms) || 1
    qty.value = Object.fromEntries(rooms.value.map((r) => [r.room_type_id, Math.min(wanted, r.rooms_left)]))
  } catch {
    rooms.value = []
  } finally {
    roomsLoading.value = false
  }
}
watch(dates, loadRooms, { immediate: true })

// 这一行选的房间住不住得下全部客人
const fits = (room) => room.capacity * (qty.value[room.room_type_id] || 0) >= guests.value

// 这种房型、这几天是不是已经在购物车里（按钮显示 Added）
const inCart = (room) =>
  cart.hotels.some(
    (x) => x.room_type_id === room.room_type_id && x.check_in === dates.value[0] && x.check_out === dates.value[1],
  )

// 加入行程：人数 = 客人数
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
    <!-- 加载中：大图位置先放一块骨架屏 -->
    <div v-if="loading" class="skeleton hero-skeleton" />

    <template v-else-if="hotel">
      <RouterLink :to="backLink" class="back"><el-icon><ArrowLeft /></el-icon>Back to hotels in {{ hotel.city }}</RouterLink>

      <!-- ========== 大图 + 压在图上的名称 ========== -->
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

      <!-- 三块用网格区域排：宽屏时 about、rooms 在左，stay 在右边跨两行；窄屏时 about → stay → rooms -->
      <div class="layout">
        <section class="about surface">
          <h3>About this hotel</h3>
          <p>{{ hotel.description || 'No description yet.' }}</p>
        </section>

        <!-- ========== Your stay ========== -->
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

        <!-- ========== 房型 ========== -->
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
            <!-- 剩余为 0 的房型加上 sold-out 类，整张卡片变灰 -->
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
                <!-- 最多选到剩余间数（最多 10 间）；售罄时最小值和最大值都是 0，两个按钮都不能点 -->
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
                  <!-- 住不下时提示，按钮禁用 -->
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

/* ---------- 大图 ---------- */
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

/* ---------- 三块的网格区域 ---------- */
/* grid-template-areas：用名字画出布局。宽屏两列：左列 about 在上、rooms 在下；右列 stay 跨两行 */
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
/* Your stay：sticky 让它在右栏里滚动时一直贴在导航栏下面 */
.stay {
  grid-area: stay;
  position: sticky;
  top: calc(var(--tg-header-height) + 16px);
  padding: 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
/* 日期范围选择器默认固定 350 像素宽，会超出这张卡片，改成跟卡片一样宽。
   el-date-picker 的根元素拿不到本组件的 scoped 标记，所以要用 :deep() 才能选中它 */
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

/* ---------- 房型卡片 ---------- */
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
/* 售罄：整张卡片变淡 */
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
