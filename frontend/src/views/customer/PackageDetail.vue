<!--
  PackageDetail.vue —— 套餐详情页（地址 /packages/1）
  上面是大图，城市和套餐名称压在图上；
  下面两栏：
    左边：一排要点（评分、天数、几人订过、几期可选）→ 简介 → 每天的行程（Day 1、Day 2… 竖着连成一条线）
          → 评价：顶部是大号平均分 + 5 星到 1 星的分布条（后端返回 rating_counts），下面是评价列表（分页）；
    右边：预订卡片，滚动时一直在：出发日期做成可以点选的卡片（显示剩余名额，名额为 0 的不能选、
          少于 3 个标红）、人数、总价 = 每人价格 × 人数、加入行程。
  出发日期只列出今天以后的（报告 Q5）。
-->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  ArrowLeft,
  Calendar,
  Check,
  CircleCheck,
  Clock,
  Location,
  RefreshLeft,
  StarFilled,
  User,
} from '@element-plus/icons-vue'
import CoverImage from '@/components/CoverImage.vue'
import NumberStepper from '@/components/NumberStepper.vue'
import PriceTag from '@/components/PriceTag.vue'
import RatingBadge from '@/components/RatingBadge.vue'
import { getPackage, getPackageReviews } from '@/api/catalog'
import { useCartStore } from '@/stores/cart'
import { addToTrip } from '@/utils/trip'
import { dayMonth, formatDate, initials, plural, ratingLabel } from '@/utils/format'

const route = useRoute()
const cart = useCartStore()

const pkg = ref(null)
const loading = ref(true)
const scheduleId = ref(null)   // 选中的出发日期编号
const people = ref(2)          // 人数

// 评价列表和分页
const reviews = ref([])
const reviewTotal = ref(0)
const reviewPage = ref(1)
const reviewSize = 5

// 行程是多行文本，一天一行；拆成数组，空行去掉；
// 行程文字本身以「Day 1: 」开头时去掉这个前缀，避免和左边的 Day 1 重复
const days = computed(() =>
  (pkg.value?.itinerary || '')
    .split('\n')
    .map((s) => s.trim().replace(/^Day\s*\d+\s*:\s*/i, ''))
    .filter(Boolean),
)
// 当前选中的那一期
const schedule = computed(() => pkg.value?.schedules.find((s) => s.schedule_id === scheduleId.value))
// 选中那一期的名额够不够这么多人
const enoughSlots = computed(() => !schedule.value || schedule.value.available_slots >= people.value)
// 这一期是不是已经在购物车里（按钮显示 Added）
const inCart = computed(() => cart.packages.some((x) => x.schedule_id === scheduleId.value))
// 还有名额的期数（要点那一排显示「N departures」）
const openDepartures = computed(() => pkg.value?.schedules.filter((s) => s.available_slots > 0).length || 0)

// 分布条的长度：这个星级的条数占全部评价的百分比
const barWidth = (count) => `${pkg.value.review_count ? (count / pkg.value.review_count) * 100 : 0}%`

async function loadReviews() {
  try {
    const data = await getPackageReviews(route.params.id, { page: reviewPage.value, size: reviewSize })
    reviews.value = data.items
    reviewTotal.value = data.total
  } catch {
    reviews.value = []
  }
}

onMounted(async () => {
  try {
    pkg.value = await getPackage(route.params.id)
    // 默认选中第一个还有名额的出发日期
    scheduleId.value = pkg.value.schedules.find((s) => s.available_slots > 0)?.schedule_id ?? null
  } finally {
    loading.value = false
  }
  loadReviews()
})

function add() {
  const s = schedule.value
  addToTrip(
    'packages',
    {
      schedule_id: s.schedule_id,
      package_id: pkg.value.package_id,
      title: pkg.value.title,
      city: pkg.value.city,
      start_date: s.start_date,
      end_date: s.end_date,
      price: Number(pkg.value.base_price),
    },
    people.value,
  )
}
</script>

<template>
  <div class="page">
    <div v-if="loading" class="skeleton hero-skeleton" />

    <template v-else-if="pkg">
      <RouterLink to="/packages" class="back"><el-icon><ArrowLeft /></el-icon>All tour packages</RouterLink>

      <!-- ========== 大图 + 压在图上的名称 ========== -->
      <div class="hero">
        <CoverImage :src="pkg.image_url" :text="pkg.title" height="380px" />
        <div class="hero-shade" />
        <div class="hero-text">
          <span class="chip dark"><el-icon><Location /></el-icon>{{ pkg.city }}, {{ pkg.country }}</span>
          <h1>{{ pkg.title }}</h1>
        </div>
      </div>

      <div class="layout">
        <!-- ========== 左边 ========== -->
        <div class="main">
          <!-- 一排要点 -->
          <div class="facts surface">
            <div class="fact">
              <span class="icon-circle"><el-icon><StarFilled /></el-icon></span>
              <div>
                <RatingBadge :rating="pkg.avg_rating" :count="pkg.review_count" compact />
                <div class="muted">{{ pkg.review_count ? plural(pkg.review_count, 'review') : 'Be the first to review' }}</div>
              </div>
            </div>
            <div class="fact">
              <span class="icon-circle"><el-icon><Clock /></el-icon></span>
              <div>
                <strong>{{ plural(pkg.duration_days, 'day') }}</strong>
                <div class="muted">Day-by-day plan</div>
              </div>
            </div>
            <div class="fact">
              <span class="icon-circle"><el-icon><User /></el-icon></span>
              <div>
                <strong>{{ plural(pkg.people_sold, 'traveler') }}</strong>
                <div class="muted">booked so far</div>
              </div>
            </div>
            <div class="fact">
              <span class="icon-circle"><el-icon><Calendar /></el-icon></span>
              <div>
                <strong>{{ plural(openDepartures, 'departure') }}</strong>
                <div class="muted">open for booking</div>
              </div>
            </div>
          </div>

          <section class="card surface">
            <h3>Overview</h3>
            <p class="overview">{{ pkg.description }}</p>
          </section>

          <section class="card surface">
            <h3>Itinerary</h3>
            <!-- ol：有序列表。每天一个圆形序号，序号之间用竖线连起来（竖线是 li 的 ::before 画的） -->
            <ol class="itinerary">
              <li v-for="(d, i) in days" :key="i">
                <span class="day-no">{{ i + 1 }}</span>
                <div class="day-body">
                  <span class="day-label">Day {{ i + 1 }}</span>
                  <p>{{ d }}</p>
                </div>
              </li>
            </ol>
          </section>

          <section class="card surface">
            <h3>Reviews</h3>
            <!-- 评分汇总：左边大号平均分，右边 5 根分布条 -->
            <div v-if="pkg.review_count" class="review-summary">
              <div class="big-score">
                <strong>{{ Number(pkg.avg_rating).toFixed(1) }}</strong>
                <span class="accent">{{ ratingLabel(pkg.avg_rating) }}</span>
                <span class="muted">{{ plural(pkg.review_count, 'review') }}</span>
              </div>
              <div class="bars">
                <div v-for="r in pkg.rating_counts" :key="r.rating" class="bar-row">
                  <span class="bar-label">{{ r.rating }}<el-icon class="star"><StarFilled /></el-icon></span>
                  <div class="bar"><div class="fill" :style="{ width: barWidth(r.count) }" /></div>
                  <span class="muted bar-count">{{ r.count }}</span>
                </div>
              </div>
            </div>

            <div v-for="r in reviews" :key="r.review_id" class="review">
              <span class="avatar">{{ initials(r.full_name) }}</span>
              <div class="review-body">
                <div class="review-head">
                  <strong>{{ r.full_name }}</strong>
                  <el-rate :model-value="r.rating" disabled size="small" />
                  <span class="muted">{{ formatDate(r.created_at) }}</span>
                </div>
                <p v-if="r.comment">{{ r.comment }}</p>
              </div>
            </div>
            <el-empty v-if="!reviews.length" description="No reviews yet. Reviews come from travelers who completed this trip." :image-size="70" />
            <div class="pager">
              <el-pagination
                v-model:current-page="reviewPage"
                :page-size="reviewSize"
                :total="reviewTotal"
                layout="prev, pager, next"
                hide-on-single-page
                @current-change="loadReviews"
              />
            </div>
          </section>
        </div>

        <!-- ========== 右边：预订卡片，滚动时贴在顶部（sticky） ========== -->
        <aside class="book surface">
          <PriceTag :value="pkg.base_price" prefix="from" unit="/ person" size="lg" />

          <h4>Choose a departure</h4>
          <div v-if="pkg.schedules.length" class="dates">
            <!-- 每一期一张小卡片：选中的主色描边；名额为 0 的禁用 -->
            <button
              v-for="s in pkg.schedules"
              :key="s.schedule_id"
              type="button"
              class="date-card"
              :class="{ active: s.schedule_id === scheduleId }"
              :disabled="s.available_slots === 0"
              @click="scheduleId = s.schedule_id"
            >
              <strong>{{ dayMonth(s.start_date) }} – {{ formatDate(s.end_date) }}</strong>
              <span v-if="s.available_slots === 0" class="muted">Full</span>
              <span v-else :class="s.available_slots < 3 ? 'danger-text' : 'muted'">
                {{ s.available_slots < 3 ? `Only ${s.available_slots} left` : `${s.available_slots} slots left` }}
              </span>
            </button>
          </div>
          <el-empty v-else description="No upcoming departures" :image-size="60" />

          <div class="row">
            <span>Travelers</span>
            <NumberStepper v-model="people" :min="1" :max="9" />
          </div>
          <div v-if="!enoughSlots" class="danger-text small">Only {{ plural(schedule.available_slots, 'slot') }} left on this date</div>

          <div class="total-row">
            <span>Total for {{ plural(people, 'traveler') }}</span>
            <PriceTag :value="pkg.base_price * people" size="lg" />
          </div>
          <el-button v-if="inCart" round size="large" class="full" disabled :icon="Check">Added to your trip</el-button>
          <el-button v-else type="primary" round size="large" class="full" :disabled="!schedule || !enoughSlots" @click="add">
            Add to trip
          </el-button>

          <ul class="assurances">
            <li><el-icon><CircleCheck /></el-icon>Instant confirmation after payment</li>
            <li><el-icon><RefreshLeft /></el-icon>Cancel any time before departure</li>
          </ul>
        </aside>
      </div>
    </template>

    <el-empty v-else description="Package not found" />
  </div>
</template>

<style scoped>
.hero-skeleton {
  height: 380px;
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
  bottom: 26px;
  color: #fff;
}
.hero-text h1 {
  margin: 10px 0 0;
  font-size: 40px;
  font-weight: 800;
  letter-spacing: -0.02em;
}

/* ---------- 两栏 ---------- */
.layout {
  display: grid;
  grid-template-columns: 1fr 360px;
  gap: 20px;
  align-items: start;
}
.main {
  display: flex;
  flex-direction: column;
  gap: 16px;
  min-width: 0;
}

/* 一排要点：四格 */
.facts {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  padding: 16px 18px;
}
.fact {
  display: flex;
  align-items: center;
  gap: 10px;
}
.card {
  padding: 20px 22px;
}
.card h3 {
  margin: 0 0 12px;
  font-size: 18px;
}
.overview {
  margin: 0;
  line-height: 1.7;
  color: #475467;
}

/* ---------- 行程：竖着的时间线 ---------- */
.itinerary {
  list-style: none; /* 去掉有序列表自带的 1. 2. 3. */
  margin: 0;
  padding: 0;
}
.itinerary li {
  position: relative;
  display: flex;
  gap: 14px;
  padding-bottom: 18px;
}
/* 连接线：从这一天的圆圈下面画到下一天的圆圈；最后一天不画 */
.itinerary li:not(:last-child)::before {
  content: '';
  position: absolute;
  left: 15px;
  top: 34px;
  bottom: 2px;
  width: 2px;
  background: var(--tg-primary-soft);
}
.day-no {
  width: 32px;
  height: 32px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--tg-gradient);
  color: #fff;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.day-label {
  font-size: 12px;
  font-weight: 700;
  color: var(--tg-primary);
}
.day-body p {
  margin: 2px 0 0;
  line-height: 1.6;
}

/* ---------- 评价 ---------- */
.review-summary {
  display: flex;
  gap: 28px;
  align-items: center;
  padding: 16px;
  margin-bottom: 8px;
  border-radius: var(--tg-radius);
  background: #f6f9fe;
}
.big-score {
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 110px;
}
.big-score strong {
  font-size: 44px;
  font-weight: 800;
  line-height: 1;
}
.big-score .accent {
  font-weight: 700;
}
.bars {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.bar-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.bar-label {
  width: 30px;
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-weight: 600;
}
.star {
  color: #f5a623;
}
/* 分布条：浅灰底，里面一段主色，长度是这个星级的占比 */
.bar {
  flex: 1;
  height: 8px;
  border-radius: 999px;
  background: #e6ebf2;
  overflow: hidden;
}
.fill {
  height: 100%;
  border-radius: 999px;
  background: var(--tg-gradient);
}
.bar-count {
  width: 16px;
  text-align: right;
}
.review {
  display: flex;
  gap: 12px;
  padding: 14px 0;
  border-bottom: 1px solid var(--tg-border);
}
.avatar {
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--tg-primary-soft);
  color: var(--tg-primary);
  font-weight: 800;
  font-size: 13px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.review-head {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.review-body p {
  margin: 6px 0 0;
  line-height: 1.6;
}

/* ---------- 预订卡片 ---------- */
.book {
  position: sticky;
  top: calc(var(--tg-header-height) + 16px);
  padding: 22px;
  box-shadow: var(--tg-shadow);
}
.book h4 {
  margin: 18px 0 10px;
}
.dates {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.date-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 12px 14px;
  border: 1px solid var(--tg-border);
  border-radius: 12px;
  background: #fff;
  color: var(--tg-text);
  font-size: 14px;
  text-align: left;
  cursor: pointer;
  transition: all 0.15s;
}
.date-card:hover:not(:disabled) {
  border-color: var(--el-color-primary-light-5); /* main.css 里定义的浅一号主色 */
}
.date-card.active {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
  box-shadow: 0 0 0 3px rgba(10, 108, 255, 0.12);
}
.date-card:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}
.row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-top: 16px;
}
.total-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin: 18px 0 14px;
  padding-top: 16px;
  border-top: 1px dashed var(--tg-border);
}
.full {
  width: 100%;
}
.assurances {
  list-style: none;
  margin: 16px 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
  color: var(--tg-text-secondary);
  font-size: 13px;
}
.assurances li {
  display: flex;
  align-items: center;
  gap: 6px;
}
.assurances .el-icon {
  color: var(--tg-success);
}
.small {
  margin-top: 6px;
}

@media (max-width: 960px) {
  .layout {
    grid-template-columns: 1fr;
  }
  .book {
    position: static;
  }
  .facts {
    grid-template-columns: repeat(2, 1fr);
  }
  .hero-text h1 {
    font-size: 28px;
  }
}
@media (max-width: 560px) {
  .review-summary {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
