<!--
  Home.vue —— 首页（地址 /）
  从上到下：
    1. 大图区（hero）：满屏宽的目的地大图 + 暗色渐变，标题压在图上；右边是半透明的「Trending now」小卡片（推荐套餐前 3）；
    2. 搜索卡：浮在大图下边缘（一半压在图上），三个标签页 Flights / Hotels / Packages，各一个「格子」搜索框；
    3. 热门目的地：8 个城市拼成大小不一的格子（便当格），按有效订单数排（报告 Q14），点击去这个城市的套餐；
    4. 两个榜单（学携程首页的榜单）：
         Top packages —— 售出人数最多的 5 个套餐，前三名带金银铜序号（视图 v_package_stats）；
         Flight deals from Jakarta —— 从雅加达飞每个目的地最便宜的一班（报告 Q21，窗口函数 ROW_NUMBER）；
    5. 推荐套餐：上面一排筛选标签（全部、按天数、按预算），点了就地切换，每行 3 个、最多 6 个；
    6. Why TravelGo：四条卖点，每条都对应一条数据库规则（见 utils/brand.js）。
  数据都是页面打开后同时请求的；还没回来时显示骨架屏（灰色占位块），不显示转圈。
-->
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Calendar, Location, OfficeBuilding, Search, Suitcase, Trophy, TrendCharts, Wallet } from '@element-plus/icons-vue'
import FlightSearchForm from '@/components/FlightSearchForm.vue'
import HotelSearchForm from '@/components/HotelSearchForm.vue'
import PackageCard from '@/components/PackageCard.vue'
import CoverImage from '@/components/CoverImage.vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import PriceTag from '@/components/PriceTag.vue'
import RatingBadge from '@/components/RatingBadge.vue'
import {
  getDestinations,
  getFeaturedPackages,
  getFlightDeals,
  getPackages,
  getPopularDestinations,
} from '@/api/catalog'
import { HERO_IMAGE, PERKS } from '@/utils/brand'
import { plural, shortDate } from '@/utils/format'

const router = useRouter()

// ---------- 搜索卡的三个标签页 ----------
const TABS = [
  { name: 'flights', label: 'Flights', icon: PlaneIcon },
  { name: 'hotels', label: 'Hotels', icon: OfficeBuilding },
  { name: 'packages', label: 'Packages', icon: Suitcase },
]
const tab = ref('flights')   // 当前选中的标签页

// 套餐的天数分组和预算分组：搜索卡的「Packages」标签页和下面推荐套餐的筛选标签都用。
// params 是发给后端 /api/packages 的筛选参数（后端本来就支持 min_days、max_days、max_price）
const TRIP_LENGTHS = [
  { value: 'any', label: 'Any length', params: {} },
  { value: 'short', label: 'Up to 3 days', params: { max_days: 3 } },
  { value: 'mid', label: '4–5 days', params: { min_days: 4, max_days: 5 } },
  { value: 'long', label: '6 days or more', params: { min_days: 6 } },
]
const BUDGETS = [
  { value: 'any', label: 'Any budget', params: {} },
  { value: '5', label: 'Under Rp 5 million', params: { max_price: 5000000 } },
  { value: '10', label: 'Under Rp 10 million', params: { max_price: 10000000 } },
  { value: '15', label: 'Under Rp 15 million', params: { max_price: 15000000 } },
]

// ---------- 页面数据 ----------
const destinations = ref([])  // 全部目的地：套餐搜索的下拉框、找出雅加达的编号
const popular = ref([])       // 热门目的地（Q14）
const featured = ref([])      // 推荐套餐（评分最高的 6 个）
const ranking = ref([])       // 售出人数最多的 5 个套餐
const deals = ref([])         // 雅加达出发的特价机票（Q21）
const loading = ref(true)

// 大图右边的「Trending now」：推荐套餐的前 3 个
const trending = computed(() => featured.value.slice(0, 3))

// 推荐套餐上面的筛选标签：「All trips」用推荐套餐；其余标签按天数或预算向后端要评分最高的 6 个
// （点击后的处理在下面的 pickFilter）
const FILTERS = [
  { key: 'all', label: 'All trips', params: null },
  ...TRIP_LENGTHS.slice(1).map((x) => ({ key: x.value, label: x.label, params: x.params })),
  { key: 'budget', label: 'Under Rp 6 million', params: { max_price: 6000000 } },
]
const filterKey = ref('all')
const filtered = ref([])          // 当前标签下显示的套餐
const filterLoading = ref(false)
const filterCache = new Map()     // 每个标签的结果只请求一次，再点直接用；Map 是「键 → 值」的字典

// 雅加达的目的地编号（机场代码 CGK），特价机票从这里出发；万一没有就用第一个目的地
const jakarta = computed(
  () => destinations.value.find((d) => d.airport_code === 'CGK') || destinations.value[0] || null,
)

onMounted(async () => {
  try {
    // Promise.all：四个请求同时发出去，等四个都回来，比一个一个发快。
    // 某一个失败时，http.js 已经弹出提示，对应的区块显示「暂无数据」
    const [dest, pop, feat, top] = await Promise.all([
      getDestinations(),
      getPopularDestinations(8),
      getFeaturedPackages(6),
      getPackages({ sort: 'sales', size: 5 }), // sort=sales：按售出人数从多到少（视图 v_package_stats）
    ])
    destinations.value = dest
    popular.value = pop
    featured.value = feat
    ranking.value = top.items
    filtered.value = feat // 推荐套餐默认显示「All trips」，就是这 6 个
    // 特价机票要先知道雅加达的编号，所以等上面的目的地回来再请求；失败了就不显示这个榜单
    if (jakarta.value) deals.value = await getFlightDeals(jakarta.value.destination_id, 5).catch(() => [])
  } catch {
    // 出错时各区块显示空状态
  } finally {
    loading.value = false
  }
})

// 点一条特价机票：直接去机票搜索结果页，搜那一天、1 个人
const dealLink = (d) => ({
  path: '/flights',
  query: {
    origin_id: jakarta.value.destination_id,
    dest_id: d.destination_id,
    date: d.depart_time.slice(0, 10), // '2026-12-18T06:00:00' 的前 10 个字符就是日期
    passengers: 1,
  },
})

// ---------- 搜索卡的「Packages」标签页 ----------
const pkgForm = reactive({ destination_id: null, length: 'any', budget: 'any' })

// 跳到套餐列表页，把选中的条件放进地址参数（套餐列表页会读这些参数并自动筛好）
function searchPackages() {
  const length = TRIP_LENGTHS.find((x) => x.value === pkgForm.length)
  const budget = BUDGETS.find((x) => x.value === pkgForm.budget)
  router.push({
    path: '/packages',
    query: {
      ...(pkgForm.destination_id ? { destination_id: pkgForm.destination_id } : {}),
      ...length.params,
      ...budget.params,
    },
  })
}

// ---------- 推荐套餐上面的筛选标签 ----------
async function pickFilter(f) {
  filterKey.value = f.key
  if (!f.params) {
    filtered.value = featured.value
    return
  }
  if (filterCache.has(f.key)) {
    filtered.value = filterCache.get(f.key)
    return
  }
  filterLoading.value = true
  try {
    const data = await getPackages({ ...f.params, sort: 'rating', size: 6 })
    filterCache.set(f.key, data.items)
    // 请求回来之前用户可能已经点了别的标签，只有还停在这个标签时才更新，免得显示错
    if (filterKey.value === f.key) filtered.value = data.items
  } catch {
    filtered.value = []
  } finally {
    filterLoading.value = false
  }
}
</script>

<template>
  <!-- ========== 1. 大图区 ========== -->
  <!-- 背景图用内联 style 设置；上面再盖一层渐变（.hero-shade），让白字在任何图片上都看得清 -->
  <section class="hero" :style="{ backgroundImage: `url(${HERO_IMAGE})` }">
    <div class="hero-shade" />
    <div class="hero-inner">
      <div class="hero-copy">
        <span class="chip glass eyebrow">
          <el-icon><PlaneIcon /></el-icon>Flights · Hotels · Tour packages
        </span>
        <h1>Where do you want<br />to go next?</h1>
        <p>Plan your whole trip in one place and pay once. Seats and rooms are checked live.</p>
      </div>

      <!-- Trending now：半透明的毛玻璃卡片，学携程首页右边大图上叠的小卡片；窄屏时隐藏 -->
      <aside v-if="trending.length" class="trending">
        <div class="trending-title"><el-icon><TrendCharts /></el-icon>Trending now</div>
        <RouterLink v-for="p in trending" :key="p.package_id" :to="`/packages/${p.package_id}`" class="trend-card">
          <CoverImage :src="p.image_url" :text="p.city" height="52px" class="trend-thumb" />
          <div class="trend-info">
            <strong>{{ p.title }}</strong>
            <span>{{ p.city }} · {{ plural(p.duration_days, 'day') }}</span>
          </div>
          <PriceTag :value="p.base_price" size="sm" class="trend-price" />
        </RouterLink>
      </aside>
    </div>
  </section>

  <!-- ========== 2. 搜索卡（往上提，压在大图的下边缘） ========== -->
  <div class="search-wrap">
    <div class="search-card">
      <div class="search-tabs" role="tablist">
        <button
          v-for="t in TABS"
          :key="t.name"
          type="button"
          role="tab"
          :class="{ active: tab === t.name }"
          @click="tab = t.name"
        >
          <el-icon><component :is="t.icon" /></el-icon>{{ t.label }}
        </button>
      </div>
      <!-- v-show 只是隐藏，不销毁：切换标签页时已经填好的内容还在 -->
      <FlightSearchForm v-show="tab === 'flights'" />
      <HotelSearchForm v-show="tab === 'hotels'" />
      <form v-show="tab === 'packages'" class="tg-search tg-search--packages" @submit.prevent="searchPackages">
        <div class="field">
          <span class="field-label"><el-icon><Location /></el-icon>Destination</span>
          <el-select v-model="pkgForm.destination_id" placeholder="Anywhere" filterable clearable>
            <el-option v-for="d in destinations" :key="d.destination_id" :label="d.city" :value="d.destination_id" />
          </el-select>
          <span class="field-hint">{{ pkgForm.destination_id ? 'Only this city' : 'All destinations' }}</span>
        </div>
        <div class="field">
          <span class="field-label"><el-icon><Calendar /></el-icon>Trip length</span>
          <el-select v-model="pkgForm.length">
            <el-option v-for="x in TRIP_LENGTHS" :key="x.value" :label="x.label" :value="x.value" />
          </el-select>
          <span class="field-hint">Days including travel</span>
        </div>
        <div class="field">
          <span class="field-label"><el-icon><Wallet /></el-icon>Budget per person</span>
          <el-select v-model="pkgForm.budget">
            <el-option v-for="x in BUDGETS" :key="x.value" :label="x.label" :value="x.value" />
          </el-select>
          <span class="field-hint">Package price only</span>
        </div>
        <button type="submit" class="go-btn"><el-icon><Search /></el-icon>Search</button>
      </form>
    </div>
  </div>

  <div class="page home">
    <!-- ========== 3. 热门目的地 ========== -->
    <section class="block">
      <div class="section-head">
        <div>
          <h2>Popular <span class="accent">destinations</span></h2>
          <p>Ranked by confirmed bookings on TravelGo</p>
        </div>
        <RouterLink to="/packages" class="more-link">All packages <el-icon><ArrowRight /></el-icon></RouterLink>
      </div>

      <!-- 加载中：8 个灰色占位块，形状和真正的格子一样 -->
      <div v-if="loading" class="bento is-bento">
        <div v-for="i in 8" :key="i" class="tile skeleton" />
      </div>
      <!-- 正好 8 个时用「便当格」（第 1 个占 2×2，第 6 个占两列，刚好铺满）；数量不对时退回普通网格 -->
      <div v-else-if="popular.length" class="bento" :class="{ 'is-bento': popular.length === 8 }">
        <RouterLink
          v-for="d in popular"
          :key="d.destination_id"
          :to="{ path: '/packages', query: { destination_id: d.destination_id } }"
          class="tile"
        >
          <CoverImage :src="d.image_url" :text="d.city" height="100%" />
          <div class="tile-shade" />
          <span class="chip dark tile-chip">{{ plural(d.bookings, 'booking') }}</span>
          <div class="tile-text">
            <strong>{{ d.city }}</strong>
            <span>{{ d.country }}</span>
          </div>
        </RouterLink>
      </div>
      <el-empty v-else description="No destinations yet" />
    </section>

    <!-- ========== 4. 两个榜单 ========== -->
    <section class="block lists">
      <div class="list-card surface">
        <div class="list-head">
          <span class="icon-circle orange"><el-icon><Trophy /></el-icon></span>
          <div>
            <h3>Top packages</h3>
            <p class="muted">Most travelers booked</p>
          </div>
        </div>
        <template v-if="loading">
          <div v-for="i in 5" :key="i" class="rank-row"><div class="skeleton rank-skeleton" /></div>
        </template>
        <RouterLink v-for="(p, i) in ranking" v-else :key="p.package_id" :to="`/packages/${p.package_id}`" class="rank-row">
          <div class="rank-thumb">
            <CoverImage :src="p.image_url" :text="p.city" height="64px" />
            <!-- 序号角标：前三名金、银、铜色（no-1 / no-2 / no-3 类），其余灰色 -->
            <span class="rank-no" :class="`no-${i + 1}`">{{ i + 1 }}</span>
          </div>
          <div class="rank-info">
            <strong class="clamp-2">{{ p.title }}</strong>
            <span class="rank-meta">
              <RatingBadge :rating="p.avg_rating" :count="p.review_count" compact />
              <span class="muted">{{ plural(p.people_sold, 'traveler') }}</span>
            </span>
          </div>
          <PriceTag :value="p.base_price" prefix="from" size="sm" />
        </RouterLink>
      </div>

      <div class="list-card surface">
        <div class="list-head">
          <span class="icon-circle"><el-icon><PlaneIcon /></el-icon></span>
          <div>
            <h3>Flight deals from {{ jakarta?.city || 'Jakarta' }}</h3>
            <p class="muted">The cheapest seat on each route</p>
          </div>
        </div>
        <template v-if="loading">
          <div v-for="i in 5" :key="i" class="rank-row"><div class="skeleton rank-skeleton" /></div>
        </template>
        <template v-else>
          <RouterLink v-for="d in deals" :key="d.flight_id" :to="dealLink(d)" class="rank-row">
            <div class="rank-thumb">
              <CoverImage :src="d.image_url" :text="d.city" height="64px" />
            </div>
            <div class="rank-info">
              <strong>{{ jakarta.city }} <span class="arrow">→</span> {{ d.city }}</strong>
              <span class="muted">{{ shortDate(d.depart_time) }} · one way · {{ d.airport_code }}</span>
            </div>
            <PriceTag :value="d.price" prefix="from" size="sm" />
          </RouterLink>
          <el-empty v-if="!deals.length" description="No upcoming flights" :image-size="60" />
        </template>
      </div>
    </section>

    <!-- ========== 5. 推荐套餐 + 筛选标签 ========== -->
    <section class="block">
      <div class="section-head">
        <div>
          <h2>Recommended <span class="accent">tour packages</span></h2>
          <p>Top rated by travelers who went</p>
        </div>
        <div class="filter-chips">
          <button
            v-for="f in FILTERS"
            :key="f.key"
            type="button"
            :class="{ active: filterKey === f.key }"
            @click="pickFilter(f)"
          >
            {{ f.label }}
          </button>
        </div>
      </div>

      <div v-if="loading || filterLoading" class="grid-3">
        <div v-for="i in 3" :key="i" class="skeleton card-skeleton" />
      </div>
      <div v-else-if="filtered.length" class="grid-3">
        <PackageCard v-for="p in filtered" :key="p.package_id" :pkg="p" />
      </div>
      <el-empty v-else description="No packages match this filter yet" />
    </section>

    <!-- ========== 6. Why TravelGo ========== -->
    <section class="block perks surface">
      <h2>Why book with <span class="accent">TravelGo</span></h2>
      <div class="perk-grid">
        <div v-for="p in PERKS" :key="p.title" class="perk">
          <span class="icon-circle big"><el-icon><component :is="p.icon" /></el-icon></span>
          <h4>{{ p.title }}</h4>
          <p>{{ p.text }}</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
/* ---------- 1. 大图区 ---------- */
/* background-size: cover：图片按比例铺满整块区域；center 40%：裁剪时保留偏上的部分 */
.hero {
  position: relative;
  min-height: 480px;
  background-size: cover;
  background-position: center 40%;
  color: #fff;
}
/* 盖在图片上的渐变：左边深、右边浅，底部再加深一点，白字在任何图片上都看得清 */
.hero-shade {
  position: absolute;
  inset: 0; /* inset: 0 等于 top/right/bottom/left 都是 0，铺满父元素 */
  background:
    linear-gradient(90deg, rgba(6, 22, 48, 0.82) 0%, rgba(6, 22, 48, 0.45) 55%, rgba(6, 22, 48, 0.15) 100%),
    linear-gradient(0deg, rgba(6, 22, 48, 0.55) 0%, rgba(6, 22, 48, 0) 45%);
}
.hero-inner {
  position: relative; /* 盖在渐变层上面 */
  max-width: var(--tg-page-width);
  margin: 0 auto;
  padding: 64px 16px 132px; /* 底部多留空间，给往上提的搜索卡 */
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 32px;
}
.eyebrow {
  margin-bottom: 18px;
}
.hero h1 {
  margin: 0 0 14px;
  font-size: 52px;
  line-height: 1.08;
  font-weight: 800;
  letter-spacing: -0.03em;
}
.hero-copy p {
  margin: 0;
  max-width: 460px;
  font-size: 17px;
  opacity: 0.9;
}

/* Trending now：毛玻璃面板 */
.trending {
  width: 340px;
  flex-shrink: 0;
  padding: 14px;
  border-radius: var(--tg-radius-lg);
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.25);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
}
.trending-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 700;
  margin: 2px 4px 10px;
}
.trend-card {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px;
  border-radius: 12px;
  color: #fff;
  transition: background 0.15s;
}
.trend-card:hover {
  background: rgba(255, 255, 255, 0.14);
}
.trend-thumb {
  width: 52px;
  flex-shrink: 0;
  border-radius: 10px;
}
.trend-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.trend-info strong {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.trend-info span {
  font-size: 12px;
  opacity: 0.8;
}
/* 大图上的价格用白字（PriceTag 默认是橙红），:deep 才能改到子组件里面的元素 */
.trend-price :deep(.number) {
  color: #fff;
}

/* ---------- 2. 搜索卡 ---------- */
/* margin-top 是负数：整块往上提 96 像素，压在大图的下边缘上 */
.search-wrap {
  position: relative;
  z-index: 2;
  max-width: var(--tg-page-width);
  margin: -96px auto 0;
  padding: 0 16px;
}
.search-card {
  background: #fff;
  border-radius: var(--tg-radius-lg);
  box-shadow: var(--tg-shadow-lg);
  padding: 14px;
}
.search-tabs {
  display: flex;
  gap: 6px;
  margin-bottom: 12px;
}
.search-tabs button {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 9px 16px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--tg-text-secondary);
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}
.search-tabs button:hover {
  color: var(--tg-text);
}
.search-tabs button.active {
  background: var(--tg-primary-soft);
  color: var(--tg-primary);
}

/* ---------- 区块之间的间距 ---------- */
.home {
  padding-top: 48px;
}
.block {
  margin-bottom: 56px;
}

/* ---------- 3. 热门目的地：便当格 ---------- */
/* 4 列网格，每行高 190 像素 */
.bento {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  grid-auto-rows: 190px;
  gap: 16px;
}
/* 第 1 个格子横跨 2 列、竖跨 2 行（最热门的城市最大）；
   第 6 个横跨 2 列。这样 8 个格子正好铺满 4 列 × 3 行，不留空洞 */
.is-bento .tile:nth-child(1) {
  grid-column: span 2;
  grid-row: span 2;
}
.is-bento .tile:nth-child(6) {
  grid-column: span 2;
}
.tile {
  position: relative;
  display: block;
  overflow: hidden;
  border-radius: var(--tg-radius-lg);
  color: #fff;
}
/* 悬停时图片慢慢放大 */
.tile:hover :deep(.cover img) {
  transform: scale(1.06);
}
/* 底部的暗色渐变，让城市名清楚 */
.tile-shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(0deg, rgba(6, 22, 48, 0.75) 0%, rgba(6, 22, 48, 0) 55%);
}
.tile-chip {
  position: absolute;
  top: 14px;
  left: 14px;
}
.tile-text {
  position: absolute;
  left: 18px;
  bottom: 14px;
  display: flex;
  flex-direction: column;
}
.tile-text strong {
  font-size: 22px;
  font-weight: 800;
  letter-spacing: -0.01em;
}
/* 最大的那个格子，城市名也更大 */
.is-bento .tile:nth-child(1) .tile-text strong {
  font-size: 34px;
}
.tile-text span {
  opacity: 0.85;
}

/* ---------- 4. 两个榜单并排 ---------- */
.lists {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
}
.list-card {
  padding: 18px 18px 8px;
}
.list-head {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 8px;
}
.list-head h3 {
  margin: 0;
  font-size: 18px;
}
.list-head p {
  margin: 0;
}
.rank-row {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 10px 6px;
  border-radius: 12px;
  color: inherit;
  transition: background 0.15s;
}
.rank-row:hover {
  background: #f6f8fb;
}
.rank-row + .rank-row {
  border-top: 1px solid var(--tg-border);
}
.rank-thumb {
  position: relative;
  width: 64px;
  flex-shrink: 0;
  border-radius: 12px;
  overflow: hidden;
}
/* 序号角标：贴在缩略图左上角 */
.rank-no {
  position: absolute;
  top: 0;
  left: 0;
  min-width: 22px;
  height: 22px;
  padding: 0 6px;
  border-radius: 0 0 10px 0;
  background: #98a2b3;
  color: #fff;
  font-size: 12px;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.rank-no.no-1 {
  background: linear-gradient(135deg, #ffb800, #ff7a00); /* 金 */
}
.rank-no.no-2 {
  background: linear-gradient(135deg, #a7b4c6, #6f7f96); /* 银 */
}
.rank-no.no-3 {
  background: linear-gradient(135deg, #e0a172, #b5683b); /* 铜 */
}
.rank-info {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.rank-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.arrow {
  color: var(--tg-primary);
}
.rank-skeleton {
  width: 100%;
  height: 64px;
}

/* ---------- 5. 推荐套餐：每行 3 个 ---------- */
.grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}
.card-skeleton {
  height: 360px;
}

/* ---------- 6. Why TravelGo ---------- */
.perks {
  padding: 36px 32px;
  text-align: center;
  background: linear-gradient(180deg, #ffffff 0%, #f3f8ff 100%);
}
.perks h2 {
  margin: 0 0 28px;
  font-size: 26px;
  font-weight: 800;
}
.perk-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 24px;
}
.perk h4 {
  margin: 14px 0 6px;
  font-size: 16px;
}
.perk p {
  margin: 0;
  color: var(--tg-text-secondary);
  line-height: 1.6;
}

/* ---------- 窄屏 ---------- */
@media (max-width: 1024px) {
  .trending {
    display: none;
  }
  .grid-3 {
    grid-template-columns: repeat(2, 1fr);
  }
  .perk-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 760px) {
  .hero {
    min-height: 380px;
  }
  .hero-inner {
    padding: 40px 16px 116px;
  }
  .hero h1 {
    font-size: 34px;
  }
  .hero-copy p {
    font-size: 15px;
  }
  .search-tabs {
    overflow-x: auto; /* 三个标签放不下时可以左右滑 */
  }
  .search-tabs button {
    flex-shrink: 0;
  }
  /* 手机上便当格改成 2 列：第 1 个占一整行，第 8 个也占一整行，第 6 个恢复成普通大小 */
  .bento {
    grid-template-columns: repeat(2, 1fr);
    grid-auto-rows: 150px;
  }
  .is-bento .tile:nth-child(1) {
    grid-row: span 1;
  }
  .is-bento .tile:nth-child(6) {
    grid-column: span 1;
  }
  .is-bento .tile:nth-child(8) {
    grid-column: span 2;
  }
  .is-bento .tile:nth-child(1) .tile-text strong {
    font-size: 26px;
  }
  .lists {
    grid-template-columns: 1fr;
  }
  .grid-3,
  .perk-grid {
    grid-template-columns: 1fr;
  }
  .perks {
    padding: 28px 18px;
  }
}
</style>
