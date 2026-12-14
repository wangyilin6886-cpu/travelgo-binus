<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { OfficeBuilding, Search } from '@element-plus/icons-vue'
import PackageCard from '@/components/PackageCard.vue'
import { getDestinations, getPackages } from '@/api/catalog'
import { addDays, plural, today } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const destinations = ref([])
const packages = ref([])
const total = ref(0)
const loading = ref(false)

const num = (v) => (v === undefined || v === null || v === '' ? null : Number(v))

const filters = reactive({
  destination_id: null,
  min_price: null,
  max_price: null,
  min_days: null,
  max_days: null,
  sort: 'rating',
})
const page = ref(1)
const size = 9

const SORTS = [
  { value: 'rating', label: 'Top rated' },
  { value: 'price', label: 'Lowest price' },
  { value: 'sales', label: 'Best selling' },
]

const selectedCity = computed(() => destinations.value.find((d) => d.destination_id === filters.destination_id))

async function load() {
  loading.value = true
  try {
    const params = Object.fromEntries(Object.entries(filters).filter(([, v]) => v !== null && v !== ''))
    const data = await getPackages({ ...params, page: page.value, size })
    packages.value = data.items
    total.value = data.total
  } catch {
    packages.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

function setSort(value) {
  filters.sort = value
  search()
}

onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
})

watch(
  () => route.query,
  (q) => {
    if (route.path !== '/packages') return
    filters.destination_id = num(q.destination_id)
    filters.min_days = num(q.min_days)
    filters.max_days = num(q.max_days)
    filters.min_price = num(q.min_price)
    filters.max_price = num(q.max_price)
    search()
  },
  { immediate: true },
)

function findHotels() {
  router.push({
    path: '/hotels',
    query: {
      destination_id: filters.destination_id,
      check_in: addDays(today(), 1),
      check_out: addDays(today(), 3),
      rooms: 1,
      guests: 2,
    },
  })
}
</script>

<template>
  <div class="page">
    <h1 class="page-title">Tour <span class="accent">packages</span></h1>
    <p class="page-sub">Ready-made trips with a day-by-day plan. Pick a departure date and book in one go.</p>

    <form class="filter-bar surface" @submit.prevent="search">
      <div class="filter-item">
        <label>Destination</label>
        <el-select v-model="filters.destination_id" placeholder="Anywhere" clearable filterable>
          <el-option
            v-for="d in destinations"
            :key="d.destination_id"
            :label="`${d.city}, ${d.country}`"
            :value="d.destination_id"
          />
        </el-select>
      </div>
      <div class="filter-item">
        <label>Price per person (Rp)</label>
        <div class="range">
          <el-input-number v-model="filters.min_price" :min="0" :step="500000" placeholder="Min" controls-position="right" />
          <span class="dash">–</span>
          <el-input-number v-model="filters.max_price" :min="0" :step="500000" placeholder="Max" controls-position="right" />
        </div>
      </div>
      <div class="filter-item">
        <label>Days</label>
        <div class="range">
          <el-input-number v-model="filters.min_days" :min="1" :max="30" placeholder="Min" controls-position="right" />
          <span class="dash">–</span>
          <el-input-number v-model="filters.max_days" :min="1" :max="30" placeholder="Max" controls-position="right" />
        </div>
      </div>
      <el-button type="primary" round size="large" :icon="Search" native-type="submit" class="search-btn">Search</el-button>
    </form>

    <div class="toolbar">
      <span class="muted">{{ plural(total, 'package') }} found</span>
      <div class="pill-tabs">
        <button v-for="s in SORTS" :key="s.value" type="button" :class="{ active: filters.sort === s.value }" @click="setSort(s.value)">
          {{ s.label }}
        </button>
      </div>
    </div>

    <div v-if="loading" class="grid-3">
      <div v-for="i in 6" :key="i" class="skeleton card-skeleton" />
    </div>
    <div v-else-if="packages.length" class="grid-3">
      <PackageCard v-for="p in packages" :key="p.package_id" :pkg="p" />
    </div>
    <div v-else class="surface empty-box">
      <el-empty :description="selectedCity ? `No tour packages in ${selectedCity.city} yet` : 'No packages match your search'">
        <el-button v-if="selectedCity" type="primary" round :icon="OfficeBuilding" @click="findHotels">
          Find hotels in {{ selectedCity.city }}
        </el-button>
      </el-empty>
    </div>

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
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: 16px;
  padding: 16px 18px;
  margin-bottom: 20px;
}
.filter-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.filter-item label {
  font-size: 12px;
  font-weight: 600;
  color: var(--tg-text-secondary);
}
.filter-item .el-select {
  width: 220px;
}
.range {
  display: flex;
  align-items: center;
}
.range .el-input-number {
  width: 130px;
}
.dash {
  margin: 0 6px;
  color: var(--tg-text-secondary);
}
.search-btn {
  margin-left: auto;
}
.grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 20px;
}
.card-skeleton {
  height: 360px;
}
.empty-box {
  padding: 8px 0;
}
@media (max-width: 1024px) {
  .grid-3 {
    grid-template-columns: repeat(2, 1fr);
  }
}
@media (max-width: 640px) {
  .grid-3 {
    grid-template-columns: 1fr;
  }
  .filter-item,
  .filter-item .el-select {
    width: 100%;
  }
  .search-btn {
    margin-left: 0;
    width: 100%;
  }
}
</style>
