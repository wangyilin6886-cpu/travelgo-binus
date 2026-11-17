<!--
  FlightSearch.vue —— 机票搜索结果页（地址 /flights?origin_id=1&dest_id=2&date=2026-11-05&passengers=2）
  从上到下：
    1. 精简搜索条：一行「Jakarta (CGK) → Tokyo (NRT) · Thu, 05 Nov · 2 travelers」+「Modify search」按钮，
       滚动时贴在导航栏下面；点 Modify 才展开完整的搜索框。还没有搜索条件时直接显示完整的搜索框；
    2. 低价日历：所选日期前后共 7 天，每天能订的最低价（报告 Q20），最便宜的那天标「Lowest」，点哪天搜哪天；
    3. 左侧筛选（航空公司、价格、起飞时段）+ 右侧结果列表和排序。
       每张结果卡片：航空公司徽章、起降时间、中间一条带小飞机的航线、每人价格和总价；
       剩余座位少于 10 个时显示红色的「Only N seats left」；点击 Select 加入行程（人数 = 搜索时选的乘客数）。
  搜索条件在地址参数里：地址一变就重新请求后端（报告 Q1）；
  筛选和排序在浏览器里对已经拿到的结果做，不用重新请求。
-->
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

const flights = ref([])        // 后端返回的当天全部航班
const loading = ref(false)
const searched = ref(false)    // 是否已经搜索过（区分「还没搜」和「搜了没结果」两种空状态）
const editing = ref(false)     // 是否展开了完整的搜索框（点了 Modify search）
const destinations = ref([])   // 全部目的地：把地址里的编号换成「Jakarta (CGK)」显示在搜索条上
const calendar = ref([])       // 低价日历的 7 天
const popularRoutes = ref([])  // 还没搜索时显示的热门航线（雅加达出发的特价机票）
const jakartaId = ref(null)
const showFilters = ref(false) // 手机上筛选栏是否展开
const calendarBox = ref(null)  // 低价日历那个元素（模板里 ref="calendarBox"）

// 筛选和排序条件
const selectedAirlines = ref([])   // 勾选的航空公司；空数组表示不限
const priceRange = ref([0, 0])     // 价格范围滑块 [最低, 最高]
const timeSlots = ref([])          // 选中的起飞时段；空数组表示不限
const sort = ref('price')          // 'price' 按价格，'depart' 按起飞时间

// 起飞时段：按起飞时间的小时数划分；icon 是每个时段方块上的图标
const SLOTS = [
  { value: 'night', label: 'Night', range: '00:00–06:00', icon: MoonNight, from: 0, to: 6 },
  { value: 'morning', label: 'Morning', range: '06:00–12:00', icon: Sunrise, from: 6, to: 12 },
  { value: 'afternoon', label: 'Afternoon', range: '12:00–18:00', icon: Sunny, from: 12, to: 18 },
  { value: 'evening', label: 'Evening', range: '18:00–24:00', icon: Moon, from: 18, to: 24 },
]

// 地址里的条件齐不齐：三项都有才算一次搜索
const hasQuery = computed(() => Boolean(route.query.origin_id && route.query.dest_id && route.query.date))
// 当前地址里的乘客数（地址参数是字符串，转成数字）
const passengers = computed(() => Number(route.query.passengers) || 1)

// 目的地编号 → 「Jakarta (CGK)」；目的地列表还没回来时先显示省略号
function placeLabel(id) {
  const d = destinations.value.find((x) => x.destination_id === Number(id))
  return d ? `${d.city} (${d.airport_code})` : '…'
}

// 结果里出现过的航空公司（去重），作为筛选的选项
const airlineOptions = computed(() => [...new Set(flights.value.map((f) => f.airline))])
// 结果里的最低价和最高价，作为价格滑块的两端
const minPrice = computed(() => Math.min(...flights.value.map((f) => Number(f.price))))
const maxPrice = computed(() => Math.max(...flights.value.map((f) => Number(f.price))))

// 筛选 + 排序后的结果：页面上显示的就是它
const visibleFlights = computed(() => {
  const list = flights.value.filter((f) => {
    const price = Number(f.price)
    const hour = Number(f.depart_time.slice(11, 13)) // '2026-11-05T08:00:00' 的第 12–13 个字符就是小时
    if (selectedAirlines.value.length && !selectedAirlines.value.includes(f.airline)) return false
    if (price < priceRange.value[0] || price > priceRange.value[1]) return false
    if (timeSlots.value.length) {
      const inSlot = SLOTS.some((s) => timeSlots.value.includes(s.value) && hour >= s.from && hour < s.to)
      if (!inSlot) return false
    }
    return true
  })
  // sort 会改动原数组，上面 filter 已经生成了新数组，所以这里排序不影响 flights
  return list.sort((a, b) =>
    sort.value === 'price' ? a.price - b.price : a.depart_time.localeCompare(b.depart_time),
  )
})

// 低价日历里最低的那个价格（「Lowest」标记给它）；7 天都没有航班时是 null
const cheapestInCalendar = computed(() => {
  const prices = calendar.value.filter((d) => d.min_price !== null).map((d) => d.min_price)
  return prices.length ? Math.min(...prices) : null
})

// 低价日历：和航班同时请求，失败了就不显示（getFlightCalendar 是 silent 的，不会弹错误提示）
async function loadCalendar() {
  const { origin_id, dest_id, date } = route.query
  calendar.value = await getFlightCalendar({ origin_id, dest_id, date, passengers: passengers.value }).catch(() => [])
  // 手机上日历放不下 7 格，要左右滑。等页面按新数据画好（nextTick），把选中的那天滚到中间；
  // 只改日历自己的横向滚动位置（scrollLeft），不会让整个页面上下跳
  await nextTick()
  const box = calendarBox.value
  const active = box?.querySelector('.cal-day.active')
  if (box && active) box.scrollLeft = active.offsetLeft - (box.clientWidth - active.clientWidth) / 2
}

// 按地址参数向后端搜索
async function load() {
  // 离开本页去别的页面时，地址参数也会变一次，这时不用搜索
  if (route.path !== '/flights') return
  editing.value = false // 新的搜索开始了，收起完整搜索框
  // 条件不全（例如直接点了导航栏的 Flights）就不搜，页面显示完整的搜索框
  if (!hasQuery.value) {
    flights.value = []
    calendar.value = []
    searched.value = false
    return
  }
  loading.value = true
  loadCalendar() // 不写 await：不等日历，航班结果先回来就先显示
  try {
    const { origin_id, dest_id, date } = route.query
    flights.value = await searchFlights({ origin_id, dest_id, date, passengers: passengers.value })
    resetFilters() // 每次新搜索都重置筛选条件，价格滑块拉满
  } catch {
    flights.value = []
  } finally {
    loading.value = false
    searched.value = true
  }
}

// 清空筛选：航空公司、时段都不限，价格滑块拉到两头
function resetFilters() {
  selectedAirlines.value = []
  timeSlots.value = []
  priceRange.value = flights.value.length ? [minPrice.value, maxPrice.value] : [0, 0]
}

// 地址参数一变（新的搜索）就重新加载；immediate：页面刚打开时也执行一次
watch(() => route.query, load, { immediate: true })

onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
  // 还没有搜索条件时，搜索框下面列出几条「热门航线」（雅加达出发、每个目的地最便宜的一班），点一下直接搜
  const jakarta = destinations.value.find((d) => d.airport_code === 'CGK')
  if (jakarta) {
    jakartaId.value = jakarta.destination_id
    popularRoutes.value = await getFlightDeals(jakarta.destination_id, 6).catch(() => [])
  }
})

// 点低价日历的某一天：只换日期，其余条件不变
function pickDay(d) {
  if (d.day !== route.query.date) router.push({ path: '/flights', query: { ...route.query, date: d.day } })
}

// 点起飞时段方块：没选的加进去，已选的去掉
function toggleSlot(value) {
  timeSlots.value = timeSlots.value.includes(value)
    ? timeSlots.value.filter((v) => v !== value)
    : [...timeSlots.value, value]
}

// 热门航线的跳转地址：搜那一天、1 个人
const routeLink = (d) => ({
  path: '/flights',
  query: { origin_id: jakartaId.value, dest_id: d.destination_id, date: d.depart_time.slice(0, 10), passengers: 1 },
})

// 这个航班是不是已经在购物车里（按钮显示 Added 并禁用）
const inCart = (f) => cart.flights.some((x) => x.flight_id === f.flight_id)

// 加入行程：只保存显示需要的字段，人数就是搜索时的乘客数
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
    <!-- ========== 1. 精简搜索条 / 完整搜索框 ========== -->
    <div v-if="hasQuery && !editing" class="summary-bar surface">
      <span class="icon-circle"><el-icon><PlaneIcon class="east" /></el-icon></span>
      <div class="summary-text">
        <strong>{{ placeLabel(route.query.origin_id) }} <span class="accent">→</span> {{ placeLabel(route.query.dest_id) }}</strong>
        <span class="muted">{{ shortDate(route.query.date) }} · {{ plural(passengers, 'traveler') }} · One way</span>
      </div>
      <!-- 文字包在 btn-text 里：手机上只显示图标（main.css） -->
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

    <!-- 还没有搜索条件：显示热门航线 -->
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
      <!-- ========== 2. 低价日历 ========== -->
      <!-- ref="calendarBox"：拿到这个元素，手机上自动把选中的那天滚到中间 -->
      <div v-if="calendar.length" ref="calendarBox" class="calendar surface">
        <!-- 当天没有能订的航班时（min_price 为 null）这一格禁用，价格显示一条横线 -->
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
        <!-- ========== 3. 左侧筛选 ========== -->
        <!-- 手机上默认收起，点结果上方的「Filters」按钮才展开（open 类，规则在 main.css） -->
        <aside class="filter-panel surface" :class="{ open: showFilters }">
          <div class="panel-head">
            <h3>Filters</h3>
            <el-button link type="primary" @click="resetFilters">Reset</el-button>
          </div>

          <h4>Airlines</h4>
          <!-- 多选框组：勾选的航空公司名放进 selectedAirlines 数组 -->
          <el-checkbox-group v-model="selectedAirlines" class="vertical">
            <el-checkbox v-for="a in airlineOptions" :key="a" :value="a">{{ a }}</el-checkbox>
          </el-checkbox-group>
          <p v-if="!airlineOptions.length" class="muted">No airlines to filter</p>

          <h4>Price per person</h4>
          <template v-if="flights.length">
            <!-- range：滑块有两个点，拖出一个范围；step 每次移动 5 万 -->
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
          <!-- 四个时段方块，点一下选中（主色描边），再点取消 -->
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

        <!-- ========== 右侧结果 ========== -->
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

          <!-- 加载中：三块和结果卡片差不多大小的骨架屏 -->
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

              <!-- 起飞时间和机场 —— 飞行时长和航线 —— 到达时间和机场 -->
              <div class="times">
                <div class="point">
                  <div class="clock">{{ clock(f.depart_time) }}</div>
                  <div class="code">{{ f.origin }}</div>
                </div>
                <div class="line">
                  <span class="muted small">{{ duration(f.depart_time, f.arrive_time) }}</span>
                  <!-- 航线：圆点 — 线 — 小飞机 — 线 — 圆点 -->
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
                    <!-- 第二天才到（夜航）时显示 +1 -->
                    <sup v-if="dayOffset(f.depart_time, f.arrive_time)" class="danger-text">
                      +{{ dayOffset(f.depart_time, f.arrive_time) }}
                    </sup>
                  </div>
                  <div class="code">{{ f.destination }}</div>
                </div>
              </div>

              <div class="buy">
                <!-- 剩余座位少于 10 个时用红色标签提醒（座位数由触发器实时维护） -->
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
/* 小飞机机头朝右（图标本身朝上，转 90 度） */
.east {
  transform: rotate(90deg);
}

/* ---------- 完整搜索框 ---------- */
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

/* ---------- 热门航线（还没搜索时） ---------- */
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

/* ---------- 低价日历：7 格一排，窄屏时可以左右滑 ---------- */
/* position: relative：让每一格的 offsetLeft 从日历的左边算起（自动滚到选中那天时要用） */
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
/* 当前选中的那天：主色描边 + 浅蓝底 */
.cal-day.active {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
}
/* 最便宜的那天：价格变绿，右上角一个「Lowest」小标签 */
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

/* ---------- 左右两栏：左边筛选固定 260px，右边结果占满剩余宽度 ---------- */
.layout {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 20px;
  align-items: start;
}
/* 起飞时段：2×2 的方块 */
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

/* ---------- 结果卡片 ---------- */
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
/* 航线：两头的空心圆点、中间的线、正中一架朝右的小飞机 */
.track {
  width: 100%;
  display: flex;
  align-items: center;
  gap: 6px;
}
.bar {
  flex: 1;
  height: 2px;
  background: repeating-linear-gradient(90deg, #c7d2e2 0 6px, transparent 6px 10px); /* 虚线 */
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

/* ---------- 窄屏 ---------- */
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
