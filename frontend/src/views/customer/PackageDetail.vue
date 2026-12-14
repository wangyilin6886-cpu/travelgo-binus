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
const scheduleId = ref(null)
const people = ref(2)

const reviews = ref([])
const reviewTotal = ref(0)
const reviewPage = ref(1)
const reviewSize = 5

const days = computed(() =>
  (pkg.value?.itinerary || '')
    .split('\n')
    .map((s) => s.trim().replace(/^Day\s*\d+\s*:\s*/i, ''))
    .filter(Boolean),
)
const schedule = computed(() => pkg.value?.schedules.find((s) => s.schedule_id === scheduleId.value))
const enoughSlots = computed(() => !schedule.value || schedule.value.available_slots >= people.value)
const inCart = computed(() => cart.packages.some((x) => x.schedule_id === scheduleId.value))
const openDepartures = computed(() => pkg.value?.schedules.filter((s) => s.available_slots > 0).length || 0)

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

      <div class="hero">
        <CoverImage :src="pkg.image_url" :text="pkg.title" height="380px" />
        <div class="hero-shade" />
        <div class="hero-text">
          <span class="chip dark"><el-icon><Location /></el-icon>{{ pkg.city }}, {{ pkg.country }}</span>
          <h1>{{ pkg.title }}</h1>
        </div>
      </div>

      <div class="layout">
        <div class="main">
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

        <aside class="book surface">
          <PriceTag :value="pkg.base_price" prefix="from" unit="/ person" size="lg" />

          <h4>Choose a departure</h4>
          <div v-if="pkg.schedules.length" class="dates">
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

.itinerary {
  list-style: none;
  margin: 0;
  padding: 0;
}
.itinerary li {
  position: relative;
  display: flex;
  gap: 14px;
  padding-bottom: 18px;
}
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
  border-color: var(--el-color-primary-light-5);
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
