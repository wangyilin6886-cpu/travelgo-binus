<!--
  Dashboard.vue —— 后台首页（地址 /admin）
  评分要求的「汇总」界面之一。只调一个接口 /api/admin/dashboard，拿回全部数据：
    1. 四个统计卡片：今日订单、本月收入、客户数、待付款订单（报告 Q17）；
    2. 近 12 个月收入折线图：机票、酒店、套餐三条线（Q12）；
    3. 收入构成饼图：这 12 个月三种产品各占多少；
    4. 最新 5 单：点击进入订单详情；
    5. 低库存提醒：快卖完的航班和套餐出发日期（Q18），点击进入对应的管理页面。
-->
<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Tickets, Money, User, AlarmClock } from '@element-plus/icons-vue'
import VChart, { SERIES_COLORS } from '@/utils/charts'
import StatusTag from '@/components/StatusTag.vue'
import { getDashboard } from '@/api/admin'
import { money, formatDate } from '@/utils/format'

const router = useRouter()
const data = ref(null)
const loading = ref(true)

onMounted(async () => {
  try {
    data.value = await getDashboard()
  } finally {
    loading.value = false
  }
})

// 四个统计卡片：标题、数值、图标、颜色
const cards = computed(() => {
  const c = data.value?.cards || {}
  return [
    { label: 'Bookings today', value: c.bookings_today ?? 0, icon: Tickets, color: '#409eff' },
    { label: 'Revenue this month', value: money(c.revenue_this_month), icon: Money, color: '#67c23a' },
    { label: 'Customers', value: c.customers ?? 0, icon: User, color: '#909399' },
    { label: 'Pending payment', value: c.pending_bookings ?? 0, icon: AlarmClock, color: '#e6a23c' },
  ]
})

// 折线图的配置：ECharts 用一个配置对象（option）描述图表长什么样
const lineOption = computed(() => {
  const rows = data.value?.monthly_revenue || []
  // 一种产品一条线
  // 不用平滑曲线：平滑后两点之间的曲线会冲出实际没有的高点或低点，看起来像数据有波动
  const line = (key, name) => ({
    name,
    type: 'line',
    data: rows.map((r) => r[key]),
    itemStyle: { color: SERIES_COLORS[key] },
  })
  return {
    tooltip: { trigger: 'axis', valueFormatter: money },   // 鼠标悬停时显示这个月三种产品的收入
    legend: { top: 0 },                                    // 图例：三条线的名字
    grid: { left: 90, right: 20, top: 40, bottom: 30 },    // 图表四周留白，左边留给金额刻度
    xAxis: { type: 'category', data: rows.map((r) => r.month) },
    yAxis: { type: 'value', axisLabel: { formatter: (v) => `${v / 1e6}M` } },  // 刻度显示成「25M」
    series: [line('flights', 'Flights'), line('hotels', 'Hotels'), line('packages', 'Packages')],
  }
})

// 饼图的配置
const pieOption = computed(() => {
  const mix = data.value?.revenue_mix || {}
  return {
    tooltip: { trigger: 'item', valueFormatter: money },
    legend: { bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['40%', '70%'],            // 内外半径：中间空心的环形图
        center: ['50%', '45%'],            // 稍微往上放，给底部的图例留位置
        // 百分比写在每一块里面；写在外面的话，卡片窄时标签会被裁掉。名字看底部图例
        label: { position: 'inside', formatter: '{d}%', color: '#fff', fontWeight: 600 },
        data: [
          { name: 'Flights', value: mix.flights || 0, itemStyle: { color: SERIES_COLORS.flights } },
          { name: 'Hotels', value: mix.hotels || 0, itemStyle: { color: SERIES_COLORS.hotels } },
          { name: 'Packages', value: mix.packages || 0, itemStyle: { color: SERIES_COLORS.packages } },
        ],
      },
    ],
  }
})

// 点低库存的一项：航班去航班管理页，按航班号和日期筛选出这一班；套餐去套餐编辑页
function openLowStock(row) {
  if (row.kind === 'flight') {
    const [flightNo, date] = row.item.split(' ') // item 形如 'QZ7510 2026-12-18'
    router.push({ path: '/admin/flights', query: { flight_no: flightNo, date } })
  } else {
    router.push(`/admin/packages/${row.ref_id}`)
  }
}
</script>

<template>
  <div v-loading="loading">
    <!-- 统计卡片：el-row / el-col 是栅格布局，一行 24 份，:span="6" 占四分之一 -->
    <el-row :gutter="16" class="section">
      <el-col v-for="c in cards" :key="c.label" :xs="24" :sm="12" :lg="6">
        <el-card shadow="never" class="stat">
          <el-icon :size="36" :style="{ color: c.color }"><component :is="c.icon" /></el-icon>
          <div>
            <div class="muted">{{ c.label }}</div>
            <div class="stat-value">{{ c.value }}</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="section">
      <el-col :xs="24" :lg="16">
        <el-card shadow="never">
          <template #header><strong>Revenue, last 12 months</strong></template>
          <!-- autoresize：窗口大小变化时图表自动重画 -->
          <VChart class="chart" :option="lineOption" autoresize />
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="8">
        <el-card shadow="never">
          <template #header><strong>Revenue mix</strong></template>
          <VChart class="chart" :option="pieOption" autoresize />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="16">
      <el-col :xs="24" :lg="14">
        <el-card shadow="never">
          <template #header>
            <div class="toolbar no-margin">
              <strong>Latest bookings</strong>
              <el-button link type="primary" @click="router.push('/admin/bookings')">All bookings ›</el-button>
            </div>
          </template>
          <!-- @row-click：点击某一行时执行 -->
          <el-table
            :data="data?.latest_bookings || []"
            size="small"
            class="clickable"
            @row-click="(row) => router.push(`/admin/bookings/${row.booking_id}`)"
          >
            <!-- 卡片只占一半多宽（约 600px），放不下 5 列：下单日期放在订单号下面一行，避免出现横向滚动条 -->
            <el-table-column label="Booking" min-width="150">
              <template #default="{ row }">
                <div>{{ row.booking_code }}</div>
                <div class="muted">{{ formatDate(row.created_at) }}</div>
              </template>
            </el-table-column>
            <el-table-column prop="customer_name" label="Customer" min-width="110" show-overflow-tooltip />
            <el-table-column label="Status" width="140">
              <template #default="{ row }"><StatusTag :status="row.status" /></template>
            </el-table-column>
            <el-table-column label="Total" width="130" align="right">
              <template #default="{ row }">{{ money(row.total_amount) }}</template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
      <el-col :xs="24" :lg="10">
        <el-card shadow="never">
          <template #header><strong>Low stock</strong> <span class="muted">(flights &lt; 5 seats, departures &lt; 3 slots)</span></template>
          <el-table :data="data?.low_stock || []" size="small" class="clickable" empty-text="Nothing is running low" @row-click="openLowStock">
            <el-table-column label="Type" width="90">
              <template #default="{ row }">
                <el-tag size="small" :type="row.kind === 'flight' ? 'primary' : 'warning'">{{ row.kind }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="item" label="Item" min-width="200" />
            <el-table-column label="Left" width="70" align="center">
              <template #default="{ row }"><span class="danger-text">{{ row.left_count }}</span></template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stat {
  margin-bottom: 16px;
}
.stat :deep(.el-card__body) {
  display: flex;
  align-items: center;
  gap: 16px;
}
.stat-value {
  font-size: 24px;
  font-weight: 600;
  margin-top: 4px;
}
.no-margin {
  margin-bottom: 0;
}
/* 可点击的表格：鼠标移上去显示手形 */
.clickable :deep(.el-table__row) {
  cursor: pointer;
}
</style>
