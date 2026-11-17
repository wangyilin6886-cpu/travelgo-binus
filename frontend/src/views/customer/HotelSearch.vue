<!--
  HotelSearch.vue —— 酒店搜索结果页
  地址：/hotels?destination_id=2&check_in=2026-11-05&check_out=2026-11-10&rooms=1&guests=2
  从上到下：
    1. 精简搜索条：「Tokyo, Japan · 05 Nov → 10 Nov · 5 nights · 1 room · 2 guests」+「Modify search」；
       还没有搜索条件时直接显示完整的搜索框；
    2. 左侧筛选（酒店星级、每晚价格）+ 右侧结果列表和排序。
       结果是有空房、住得下的酒店（报告 Q2：逐晚算剩余房间），每家显示图片、星级、地址、
       剩余房间（3 间以内标红）、最低每晚价格和住这几晚的总价。点击 View rooms 进入酒店详情，搜索条件原样带过去。
  星级和价格筛选在浏览器里做（和机票页一样），不用重新请求后端。
-->
<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { CircleCheck, Close, Edit, Filter, Location, OfficeBuilding, StarFilled } from '@element-plus/icons-vue'
import HotelSearchForm from '@/components/HotelSearchForm.vue'
import CoverImage from '@/components/CoverImage.vue'
import PriceTag from '@/components/PriceTag.vue'
import { getDestinations, searchHotels } from '@/api/catalog'
import { dayMonth, money, nights, plural } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const hotels = ref([])
const loading = ref(false)
const searched = ref(false)
const editing = ref(false)        // 是否展开了完整的搜索框
const showFilters = ref(false)    // 手机上筛选栏是否展开
const destinations = ref([])

// 筛选和排序：都在浏览器里做
const stars = ref([])             // 勾选的星级，如 [4, 5]；空数组表示不限
const priceRange = ref([0, 0])    // 每晚价格范围
const sort = ref('price')         // 'price' 便宜的在前，'stars' 星级高的在前

const hasQuery = computed(() => Boolean(route.query.destination_id && route.query.check_in && route.query.check_out))
// 一共几晚，用来算「住这几晚总共多少钱」
const nightCount = computed(() => nights(route.query.check_in, route.query.check_out))
const guests = computed(() => Number(route.query.guests) || 1)
const rooms = computed(() => Number(route.query.rooms) || 1)

// 地址里的城市编号 → 「Tokyo, Japan」
const cityLabel = computed(() => {
  const d = destinations.value.find((x) => x.destination_id === Number(route.query.destination_id))
  return d ? `${d.city}, ${d.country}` : '…'
})

const minPrice = computed(() => Math.min(...hotels.value.map((h) => Number(h.price_from))))
const maxPrice = computed(() => Math.max(...hotels.value.map((h) => Number(h.price_from))))

// 筛选 + 排序后的酒店：页面上显示的就是它
const visibleHotels = computed(() => {
  const list = hotels.value.filter((h) => {
    if (stars.value.length && !stars.value.includes(h.star_rating)) return false
    const price = Number(h.price_from)
    return price >= priceRange.value[0] && price <= priceRange.value[1]
  })
  return list.sort((a, b) =>
    sort.value === 'price' ? a.price_from - b.price_from : b.star_rating - a.star_rating || a.price_from - b.price_from,
  )
})

async function load() {
  if (route.path !== '/hotels') return
  editing.value = false
  if (!hasQuery.value) {
    hotels.value = []
    searched.value = false
    return
  }
  // 开发文档的规则：退房要晚于入住、最多 30 晚，不符合时不发请求（有人手动改地址时会出现）
  if (nightCount.value < 1 || nightCount.value > 30) {
    hotels.value = []
    searched.value = true
    return
  }
  loading.value = true
  try {
    const { destination_id, check_in, check_out } = route.query
    hotels.value = await searchHotels({ destination_id, check_in, check_out, rooms: rooms.value, guests: guests.value })
    resetFilters()
  } catch {
    hotels.value = []
  } finally {
    loading.value = false
    searched.value = true
  }
}

function resetFilters() {
  stars.value = []
  priceRange.value = hotels.value.length ? [minPrice.value, maxPrice.value] : [0, 0]
}

// 地址参数变了（新的搜索）就重新加载
watch(() => route.query, load, { immediate: true })

onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
})

// 进入酒店详情，把日期、房间数、客人数带过去
function viewRooms(hotel) {
  const { check_in, check_out } = route.query
  router.push({
    path: `/hotels/${hotel.hotel_id}`,
    query: { check_in, check_out, rooms: rooms.value, guests: guests.value },
  })
}
</script>

<template>
  <div class="page">
    <!-- ========== 1. 精简搜索条 / 完整搜索框 ========== -->
    <div v-if="hasQuery && !editing" class="summary-bar surface">
      <span class="icon-circle"><el-icon><OfficeBuilding /></el-icon></span>
      <div class="summary-text">
        <strong>{{ cityLabel }}</strong>
        <span class="muted">
          {{ dayMonth(route.query.check_in) }} → {{ dayMonth(route.query.check_out) }} ·
          {{ plural(nightCount, 'night') }} · {{ plural(rooms, 'room') }} · {{ plural(guests, 'guest') }}
        </span>
      </div>
      <!-- 文字包在 btn-text 里：手机上只显示图标（main.css） -->
      <el-button round :icon="Edit" aria-label="Modify search" @click="editing = true">
        <span class="btn-text">Modify search</span>
      </el-button>
    </div>
    <div v-else class="search-box surface">
      <div class="search-box-head">
        <div>
          <h1 class="page-title">{{ hasQuery ? 'Change your search' : 'Find a hotel' }}</h1>
          <p class="muted">Live room availability for every night of your stay</p>
        </div>
        <el-button v-if="hasQuery" circle :icon="Close" title="Close" aria-label="Close" @click="editing = false" />
      </div>
      <HotelSearchForm :initial="route.query" />
    </div>

    <el-empty v-if="!hasQuery" description="Choose a city and your dates to see hotels with free rooms" />

    <div v-else class="layout">
      <!-- ========== 2. 左侧筛选 ========== -->
      <!-- 手机上默认收起，点结果上方的「Filters」按钮才展开（open 类，规则在 main.css） -->
      <aside class="filter-panel surface" :class="{ open: showFilters }">
        <div class="panel-head">
          <h3>Filters</h3>
          <el-button link type="primary" @click="resetFilters">Reset</el-button>
        </div>
        <h4>Hotel class</h4>
        <el-checkbox-group v-model="stars" class="vertical">
          <el-checkbox v-for="s in [5, 4, 3, 2, 1]" :key="s" :value="s">
            <span class="star-line">
              <el-icon v-for="i in s" :key="i" class="star"><StarFilled /></el-icon>
            </span>
          </el-checkbox>
        </el-checkbox-group>

        <h4>Price per night</h4>
        <template v-if="hotels.length">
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
        <p v-else class="muted">No prices to filter</p>
      </aside>

      <!-- ========== 右侧结果 ========== -->
      <div class="results">
        <div class="toolbar">
          <span class="muted">{{ plural(visibleHotels.length, 'hotel') }} with free rooms for your dates</span>
          <el-button round :icon="Filter" class="filter-toggle" @click="showFilters = !showFilters">
            {{ showFilters ? 'Hide filters' : 'Filters' }}
          </el-button>
          <div class="pill-tabs">
            <button type="button" :class="{ active: sort === 'price' }" @click="sort = 'price'">Lowest price</button>
            <button type="button" :class="{ active: sort === 'stars' }" @click="sort = 'stars'">Hotel class</button>
          </div>
        </div>

        <template v-if="loading">
          <div v-for="i in 3" :key="i" class="skeleton hotel-skeleton" />
        </template>

        <template v-else>
          <article v-for="h in visibleHotels" :key="h.hotel_id" class="hotel surface" @click="viewRooms(h)">
            <div class="image">
              <CoverImage :src="h.image_url" :text="h.name" height="100%" />
            </div>
            <div class="info">
              <h3>{{ h.name }}</h3>
              <!-- 酒店星级（档次）：几颗实心星 -->
              <div class="star-line">
                <el-icon v-for="i in h.star_rating" :key="i" class="star"><StarFilled /></el-icon>
              </div>
              <div class="address muted"><el-icon><Location /></el-icon>{{ h.address }}</div>
              <div class="tags">
                <!-- 剩余房间由 Q2 逐晚算出；3 间以内用红色标签提醒 -->
                <span v-if="h.rooms_left <= 3" class="chip red">Only {{ plural(h.rooms_left, 'room') }} left</span>
                <span v-else class="chip blue">{{ h.rooms_left }} rooms left for your dates</span>
                <span class="chip green"><el-icon><CircleCheck /></el-icon>Instant confirmation</span>
              </div>
            </div>
            <div class="buy">
              <PriceTag :value="h.price_from" prefix="from" unit="/ night" size="lg" />
              <span class="muted small">{{ money(h.price_from * nightCount) }} for {{ plural(nightCount, 'night') }}</span>
              <!-- @click.stop：按钮的点击不再往外传给整张卡片（卡片本身也能点，避免触发两次） -->
              <el-button type="primary" round class="view-btn" @click.stop="viewRooms(h)">View rooms</el-button>
            </div>
          </article>

          <div v-if="searched && !visibleHotels.length" class="surface empty-box">
            <el-empty
              :description="hotels.length ? 'No hotels match your filters' : 'No hotels with free rooms for this search'"
            >
              <el-button v-if="hotels.length" round @click="resetFilters">Clear filters</el-button>
            </el-empty>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>

<style scoped>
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

.layout {
  display: grid;
  grid-template-columns: 260px 1fr;
  gap: 20px;
  align-items: start;
}
/* 一排金色的小星星 */
.star-line {
  display: inline-flex;
  gap: 2px;
}
.star {
  color: #f5a623;
}

.results {
  min-height: 200px;
}
.hotel-skeleton {
  height: 190px;
  margin-bottom: 14px;
}
/* 酒店卡片：左图、中间信息、右边价格；整张卡片都能点 */
.hotel {
  display: flex;
  min-height: 190px;
  margin-bottom: 14px;
  overflow: hidden;
  cursor: pointer;
  transition: box-shadow 0.2s, border-color 0.2s;
}
.hotel:hover {
  border-color: #cfdcf0;
  box-shadow: var(--tg-shadow);
}
.hotel:hover :deep(.cover img) {
  transform: scale(1.06);
}
.image {
  width: 280px;
  flex-shrink: 0;
  overflow: hidden;
}
.info {
  flex: 1;
  min-width: 0;
  padding: 18px 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.info h3 {
  margin: 0;
  font-size: 19px;
  font-weight: 800;
}
.address {
  display: flex;
  align-items: center;
  gap: 4px;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: auto; /* 标签放在信息区的最底下 */
}
.buy {
  width: 230px;
  padding: 18px 20px;
  border-left: 1px dashed var(--tg-border);
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  justify-content: center;
  gap: 4px;
  text-align: right;
}
.view-btn {
  margin-top: 8px;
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
  .hotel {
    flex-direction: column;
  }
  .image {
    width: 100%;
    height: 180px;
  }
  .buy {
    width: auto;
    border-left: 0;
    border-top: 1px dashed var(--tg-border);
    align-items: flex-start;
    text-align: left;
  }
}
</style>
