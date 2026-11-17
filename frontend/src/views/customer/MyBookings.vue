<!--
  MyBookings.vue —— 我的订单（地址 /my-bookings，需要登录）
  上面是按状态分的胶囊按钮（全部、待付款、已确认、已完成、已取消），
  下面是订单卡片：左边是订单里包含的产品图标（机票、酒店、套餐各一个圆），
  中间是订单号 + 状态标签、行程日期、旅客人数、下单时间，右边是总额；
  待付款的订单在卡片底部显示付款倒计时。点击卡片进入订单详情。分页显示（报告 Q9）。
-->
<script setup>
import { ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, OfficeBuilding, Suitcase } from '@element-plus/icons-vue'
import StatusTag from '@/components/StatusTag.vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import PayCountdown from '@/components/PayCountdown.vue'
import PriceTag from '@/components/PriceTag.vue'
import { myBookings } from '@/api/bookings'
import { formatDate, formatDateTime, ITEM_LABELS, plural } from '@/utils/format'

const router = useRouter()

// 当前标签：'all' 或某个状态
const status = ref('all')
const bookings = ref([])
const total = ref(0)
const page = ref(1)
const size = 10
const loading = ref(false)

const TABS = [
  { name: 'all', label: 'All' },
  { name: 'pending', label: 'Pending payment' },
  { name: 'confirmed', label: 'Confirmed' },
  { name: 'completed', label: 'Completed' },
  { name: 'cancelled', label: 'Cancelled' },
]

// 产品类型 → 图标：后端的 item_types 是 ['flight', 'hotel', 'package'] 这样的数组
const ITEM_ICONS = { flight: PlaneIcon, hotel: OfficeBuilding, package: Suitcase }

async function load() {
  loading.value = true
  try {
    const data = await myBookings({
      status: status.value === 'all' ? undefined : status.value, // 'all' 时不传 status
      page: page.value,
      size,
    })
    bookings.value = data.items
    total.value = data.total
  } catch {
    bookings.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

// 切换标签时回到第一页并重新加载；immediate：页面打开时先加载一次
watch(
  status,
  () => {
    page.value = 1
    load()
  },
  { immediate: true },
)
</script>

<template>
  <div class="page">
    <h1 class="page-title">My bookings</h1>
    <p class="page-sub">Pay, cancel or review your trips. Click a booking to see the details.</p>

    <div class="pill-tabs tabs">
      <button v-for="t in TABS" :key="t.name" type="button" :class="{ active: status === t.name }" @click="status = t.name">
        {{ t.label }}
      </button>
    </div>

    <template v-if="loading">
      <div v-for="i in 3" :key="i" class="skeleton booking-skeleton" />
    </template>

    <template v-else>
      <article v-for="b in bookings" :key="b.booking_id" class="booking surface" @click="router.push(`/my-bookings/${b.booking_id}`)">
        <div class="row">
          <!-- 订单里包含的产品：每种一个圆形图标，鼠标停上去显示文字 -->
          <div class="item-icons">
            <span v-for="t in b.item_types" :key="t" class="icon-circle" :title="ITEM_LABELS[t] || t">
              <el-icon><component :is="ITEM_ICONS[t]" /></el-icon>
            </span>
          </div>

          <div class="main">
            <div class="code">
              <strong>{{ b.booking_code }}</strong>
              <StatusTag :status="b.status" />
            </div>
            <div class="trip">
              {{ formatDate(b.trip_start) }} – {{ formatDate(b.trip_end) }} · {{ plural(b.travelers, 'traveler') }} ·
              {{ b.item_types.map((t) => ITEM_LABELS[t] || t).join(' + ') }}
            </div>
            <div class="muted">Booked {{ formatDateTime(b.created_at) }}</div>
          </div>

          <div class="amount">
            <PriceTag :value="b.total_amount" size="md" />
            <span class="more">View details <el-icon><ArrowRight /></el-icon></span>
          </div>
        </div>
        <!-- 待付款：卡片底部显示还剩多久（超时会被事件自动取消） -->
        <PayCountdown v-if="b.status === 'pending'" :created-at="b.created_at" class="countdown" />
      </article>

      <div v-if="!bookings.length" class="surface empty-box">
        <el-empty description="No bookings here yet">
          <el-button type="primary" round @click="router.push('/')">Plan a trip</el-button>
        </el-empty>
      </div>
    </template>

    <div class="pager">
      <el-pagination
        v-model:current-page="page"
        :page-size="size"
        :total="total"
        layout="prev, pager, next"
        background
        hide-on-single-page
        @current-change="load"
      />
    </div>
  </div>
</template>

<style scoped>
.tabs {
  margin-bottom: 20px;
}
.booking-skeleton {
  height: 120px;
  margin-bottom: 14px;
}
.booking {
  padding: 18px 22px;
  margin-bottom: 14px;
  cursor: pointer;
  transition: box-shadow 0.2s, border-color 0.2s, transform 0.2s;
}
.booking:hover {
  border-color: #cfdcf0;
  box-shadow: var(--tg-shadow);
  transform: translateY(-2px);
}
.row {
  display: flex;
  align-items: center;
  gap: 18px;
}
/* 产品图标：几个圆稍微叠在一起（负的左边距），像一摞小徽章 */
.item-icons {
  display: flex;
  width: 96px;
  flex-shrink: 0;
}
.item-icons .icon-circle {
  border: 2px solid #fff;
}
.item-icons .icon-circle + .icon-circle {
  margin-left: -10px;
}
.main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.code {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
  font-size: 16px;
}
.trip {
  font-weight: 500;
}
.amount {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 6px;
}
.more {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  color: var(--tg-primary);
  font-size: 13px;
  font-weight: 600;
}
.countdown {
  margin-top: 14px;
}
.empty-box {
  padding: 8px 0;
}
@media (max-width: 700px) {
  .row {
    flex-wrap: wrap;
  }
  .item-icons {
    width: auto;
  }
  .amount {
    width: 100%;
    flex-direction: row;
    justify-content: space-between;
    align-items: center;
  }
}
</style>
