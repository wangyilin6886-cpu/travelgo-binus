<!--
  Reports.vue —— 报表（地址 /admin/reports）
  评分要求的「汇总」界面之一，每块调一个接口，对应开发文档第 10 节的查询：
    1. 按产品类型的月收入（Q12）：选月份范围，堆叠柱状图 + 表格；
    2. 畅销套餐 Top 5（Q13）；
    3. 热门目的地 Top 5（Q14）；
    4. 航班满座率（Q15）：和月收入用同一个月份范围；
    5. 酒店月入住率（Q16）：单独选一个月；
    6. 客户消费排行（Q19，窗口函数 RANK）。
-->
<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import dayjs from 'dayjs'
import VChart, { SERIES_COLORS } from '@/utils/charts'
import {
  reportMonthlyRevenue,
  reportTopPackages,
  reportTopDestinations,
  reportFlightLoad,
  reportHotelOccupancy,
  reportTopCustomers,
} from '@/api/admin'
import { money, formatTime } from '@/utils/format'

// 月份范围：默认今年 1 月到 12 月，格式 '2026-01'
const year = dayjs().year()
const months = ref([`${year}-01`, `${year}-12`])
// 入住率的月份：默认上个月
const occupancyMonth = ref(dayjs().subtract(1, 'month').format('YYYY-MM'))

// 每块报表的数据
const revenue = ref([])
const topPackages = ref([])
const topDestinations = ref([])
const flightLoad = ref([])
const occupancy = ref([])
const topCustomers = ref([])
const loading = ref({ revenue: false, load: false, occupancy: false, tops: false })

// 月收入和航班满座率都跟着月份范围走
async function loadRange() {
  if (months.value?.length !== 2) return
  const [from, to] = months.value
  // 航班满座率按起飞时间筛选：从开始月份的 1 号 00:00 到结束月份最后一天的 23:59:59
  const dateFrom = `${from}-01T00:00:00`
  const dateTo = dayjs(`${to}-01`).endOf('month').format('YYYY-MM-DDTHH:mm:ss')
  loading.value.revenue = loading.value.load = true
  try {
    ;[revenue.value, flightLoad.value] = await Promise.all([
      reportMonthlyRevenue(from, to),
      reportFlightLoad(dateFrom, dateTo),
    ])
  } catch {
    // http.js 已提示
  } finally {
    loading.value.revenue = loading.value.load = false
  }
}

async function loadOccupancy() {
  if (!occupancyMonth.value) return
  loading.value.occupancy = true
  try {
    occupancy.value = await reportHotelOccupancy(occupancyMonth.value)
  } catch {
    occupancy.value = []
  } finally {
    loading.value.occupancy = false
  }
}

// 三个排行榜和月份无关，打开页面时加载一次
async function loadTops() {
  loading.value.tops = true
  try {
    ;[topPackages.value, topDestinations.value, topCustomers.value] = await Promise.all([
      reportTopPackages(5),
      reportTopDestinations(5),
      reportTopCustomers(10),
    ])
  } catch {
    // http.js 已提示
  } finally {
    loading.value.tops = false
  }
}

onMounted(() => {
  loadRange()
  loadOccupancy()
  loadTops()
})
watch(months, loadRange)
watch(occupancyMonth, loadOccupancy)

// 月收入表格最后的合计行：el-table 的 summary-method 要返回一个数组，每一列一个值
function revenueSummary() {
  const sum = (key) => revenue.value.reduce((s, r) => s + Number(r[key]), 0)
  return ['Total', money(sum('flights')), money(sum('hotels')), money(sum('packages')), money(sum('total'))]
}

// 堆叠柱状图：每个月一根柱子，三种产品叠在一起（stack 相同的系列会叠起来）
const revenueOption = computed(() => {
  const bar = (key, name) => ({
    name,
    type: 'bar',
    stack: 'revenue',
    data: revenue.value.map((r) => r[key]),
    itemStyle: { color: SERIES_COLORS[key] },
  })
  return {
    tooltip: { trigger: 'axis', valueFormatter: money },
    legend: { top: 0 },
    grid: { left: 90, right: 20, top: 40, bottom: 30 },
    xAxis: { type: 'category', data: revenue.value.map((r) => r.month) },
    yAxis: { type: 'value', axisLabel: { formatter: (v) => `${v / 1e6}M` } },
    series: [bar('flights', 'Flights'), bar('hotels', 'Hotels'), bar('packages', 'Packages')],
  }
})

// 进度条颜色：满座率 / 入住率越高越「好」，低于 20% 显示橙色
const percentColor = (p) => (p >= 50 ? '#67c23a' : p >= 20 ? '#409eff' : '#e6a23c')
</script>

<template>
  <!-- ========== 月收入 ========== -->
  <el-card shadow="never" class="section">
    <template #header>
      <div class="toolbar no-margin">
        <strong>Monthly revenue by product</strong>
        <!-- type="monthrange"：选一个月份范围。直接给它写 style 宽度时实测没生效（被拉满整行），所以外面套一层定宽的 div -->
        <div class="range">
          <el-date-picker
            v-model="months"
            type="monthrange"
            value-format="YYYY-MM"
            start-placeholder="From"
            end-placeholder="To"
            :clearable="false"
          />
        </div>
      </div>
    </template>
    <div v-loading="loading.revenue">
      <VChart class="chart" :option="revenueOption" autoresize />
      <!-- show-summary：表格底部加一行合计 -->
      <el-table :data="revenue" size="small" show-summary :summary-method="revenueSummary">
        <el-table-column prop="month" label="Month" width="120" />
        <el-table-column label="Flights" align="right">
          <template #default="{ row }">{{ money(row.flights) }}</template>
        </el-table-column>
        <el-table-column label="Hotels" align="right">
          <template #default="{ row }">{{ money(row.hotels) }}</template>
        </el-table-column>
        <el-table-column label="Packages" align="right">
          <template #default="{ row }">{{ money(row.packages) }}</template>
        </el-table-column>
        <el-table-column label="Total" align="right">
          <template #default="{ row }"><strong>{{ money(row.total) }}</strong></template>
        </el-table-column>
      </el-table>
    </div>
  </el-card>

  <el-row :gutter="16">
    <!-- ========== 畅销套餐 ========== -->
    <el-col :xs="24" :lg="12">
      <el-card shadow="never" class="section" v-loading="loading.tops">
        <template #header><strong>Best-selling packages</strong></template>
        <el-table :data="topPackages" size="small">
          <!-- 卡片约 500px 宽：套餐名列用 min-width 并允许省略，其余列收紧，避免横向滚动 -->
          <el-table-column type="index" label="#" width="45" />
          <el-table-column prop="title" label="Package" min-width="150" show-overflow-tooltip />
          <el-table-column prop="people_sold" label="People" width="70" align="center" />
          <el-table-column label="Revenue" width="130" align="right">
            <template #default="{ row }">{{ money(row.revenue) }}</template>
          </el-table-column>
          <el-table-column prop="avg_rating" label="Rating" width="70" align="center" />
        </el-table>
      </el-card>
    </el-col>

    <!-- ========== 热门目的地 ========== -->
    <el-col :xs="24" :lg="12">
      <el-card shadow="never" class="section" v-loading="loading.tops">
        <template #header><strong>Top destinations</strong> <span class="muted">(confirmed & completed bookings)</span></template>
        <el-table :data="topDestinations" size="small">
          <el-table-column type="index" label="#" width="50" />
          <el-table-column prop="city" label="City" min-width="140" />
          <el-table-column prop="country" label="Country" min-width="120" />
          <el-table-column prop="bookings" label="Bookings" width="100" align="center" />
        </el-table>
      </el-card>
    </el-col>
  </el-row>

  <!-- ========== 航班满座率 ========== -->
  <el-card shadow="never" class="section" v-loading="loading.load">
    <template #header><strong>Flight load factor</strong> <span class="muted">({{ months[0] }} to {{ months[1] }})</span></template>
    <!-- max-height：表格超过这个高度就出现滚动条 -->
    <el-table :data="flightLoad" size="small" max-height="400">
      <el-table-column prop="flight_no" label="Flight" width="100" />
      <el-table-column label="Route" width="120">
        <template #default="{ row }">{{ row.origin }} → {{ row.destination }}</template>
      </el-table-column>
      <el-table-column label="Departure" min-width="160">
        <template #default="{ row }">{{ formatTime(row.depart_time) }}</template>
      </el-table-column>
      <el-table-column label="Sold / seats" width="120" align="center">
        <template #default="{ row }">{{ row.seats_sold }} / {{ row.total_seats }}</template>
      </el-table-column>
      <el-table-column label="Load factor" min-width="220">
        <template #default="{ row }">
          <!-- el-progress：进度条，percentage 是 0–100 的百分比 -->
          <el-progress :percentage="Number(row.load_factor_pct)" :color="percentColor(Number(row.load_factor_pct))" />
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-row :gutter="16">
    <!-- ========== 酒店月入住率 ========== -->
    <el-col :xs="24" :lg="14">
      <el-card shadow="never" class="section" v-loading="loading.occupancy">
        <template #header>
          <div class="toolbar no-margin">
            <strong>Hotel occupancy</strong>
            <el-date-picker v-model="occupancyMonth" type="month" value-format="YYYY-MM" :clearable="false" style="width: 150px" />
          </div>
        </template>
        <el-table :data="occupancy" size="small">
          <el-table-column prop="name" label="Hotel" min-width="180" />
          <el-table-column label="Room-nights sold" width="150" align="center">
            <template #default="{ row }">{{ row.room_nights_sold }} / {{ row.room_nights_available }}</template>
          </el-table-column>
          <el-table-column label="Occupancy" min-width="180">
            <template #default="{ row }">
              <el-progress :percentage="Number(row.occupancy_pct)" :color="percentColor(Number(row.occupancy_pct))" />
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </el-col>

    <!-- ========== 客户消费排行 ========== -->
    <el-col :xs="24" :lg="10">
      <el-card shadow="never" class="section" v-loading="loading.tops">
        <template #header><strong>Top customers</strong></template>
        <el-table :data="topCustomers" size="small">
          <!-- 卡片较窄：固定列收紧，金额列用 min-width，让它占剩余宽度 -->
          <el-table-column prop="spend_rank" label="Rank" width="60" align="center" />
          <el-table-column prop="full_name" label="Customer" min-width="120" show-overflow-tooltip />
          <el-table-column prop="bookings" label="Bookings" width="80" align="center" />
          <el-table-column label="Spent" min-width="140" align="right">
            <template #default="{ row }">{{ money(row.spent) }}</template>
          </el-table-column>
        </el-table>
      </el-card>
    </el-col>
  </el-row>
</template>

<style scoped>
.no-margin {
  margin-bottom: 0;
}
.range {
  width: 280px;
}
</style>
