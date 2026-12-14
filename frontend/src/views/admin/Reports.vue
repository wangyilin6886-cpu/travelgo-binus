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

const year = dayjs().year()
const months = ref([`${year}-01`, `${year}-12`])
const occupancyMonth = ref(dayjs().subtract(1, 'month').format('YYYY-MM'))

const revenue = ref([])
const topPackages = ref([])
const topDestinations = ref([])
const flightLoad = ref([])
const occupancy = ref([])
const topCustomers = ref([])
const loading = ref({ revenue: false, load: false, occupancy: false, tops: false })

async function loadRange() {
  if (months.value?.length !== 2) return
  const [from, to] = months.value
  const dateFrom = `${from}-01T00:00:00`
  const dateTo = dayjs(`${to}-01`).endOf('month').format('YYYY-MM-DDTHH:mm:ss')
  loading.value.revenue = loading.value.load = true
  try {
    ;[revenue.value, flightLoad.value] = await Promise.all([
      reportMonthlyRevenue(from, to),
      reportFlightLoad(dateFrom, dateTo),
    ])
  } catch {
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

async function loadTops() {
  loading.value.tops = true
  try {
    ;[topPackages.value, topDestinations.value, topCustomers.value] = await Promise.all([
      reportTopPackages(5),
      reportTopDestinations(5),
      reportTopCustomers(10),
    ])
  } catch {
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

function revenueSummary() {
  const sum = (key) => revenue.value.reduce((s, r) => s + Number(r[key]), 0)
  return ['Total', money(sum('flights')), money(sum('hotels')), money(sum('packages')), money(sum('total'))]
}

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

const percentColor = (p) => (p >= 50 ? '#67c23a' : p >= 20 ? '#409eff' : '#e6a23c')
</script>

<template>
  <el-card shadow="never" class="section">
    <template #header>
      <div class="toolbar no-margin">
        <strong>Monthly revenue by product</strong>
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
    <el-col :xs="24" :lg="12">
      <el-card shadow="never" class="section" v-loading="loading.tops">
        <template #header><strong>Best-selling packages</strong></template>
        <el-table :data="topPackages" size="small">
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

  <el-card shadow="never" class="section" v-loading="loading.load">
    <template #header><strong>Flight load factor</strong> <span class="muted">({{ months[0] }} to {{ months[1] }})</span></template>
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
          <el-progress :percentage="Number(row.load_factor_pct)" :color="percentColor(Number(row.load_factor_pct))" />
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-row :gutter="16">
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

    <el-col :xs="24" :lg="10">
      <el-card shadow="never" class="section" v-loading="loading.tops">
        <template #header><strong>Top customers</strong></template>
        <el-table :data="topCustomers" size="small">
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
