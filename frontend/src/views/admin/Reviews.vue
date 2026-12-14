<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { adminReviews, deleteReview, adminPackages } from '@/api/admin'
import { confirmDelete } from '@/utils/admin'
import { formatDate } from '@/utils/format'

const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const loading = ref(false)
const packages = ref([])
const filters = reactive({ package_id: null, rating: null })

async function load() {
  loading.value = true
  try {
    const data = await adminReviews({
      package_id: filters.package_id || undefined,
      rating: filters.rating || undefined,
      page: page.value,
      size,
    })
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  load()
}

onMounted(async () => {
  load()
  packages.value = await adminPackages().catch(() => [])
})

async function remove(row) {
  if (!(await confirmDelete(`the review by ${row.full_name}`))) return
  try {
    await deleteReview(row.review_id)
    ElMessage.success('Review deleted')
    load()
  } catch {
  }
}
</script>

<template>
  <el-card shadow="never">
    <div class="toolbar">
      <div class="filters">
        <el-select v-model="filters.package_id" placeholder="Any package" clearable filterable style="width: 260px" @change="search">
          <el-option v-for="p in packages" :key="p.package_id" :label="p.title" :value="p.package_id" />
        </el-select>
        <el-select v-model="filters.rating" placeholder="Any rating" clearable style="width: 140px" @change="search">
          <el-option v-for="n in [5, 4, 3, 2, 1]" :key="n" :label="`${n} star${n > 1 ? 's' : ''}`" :value="n" />
        </el-select>
      </div>
      <span class="muted">{{ total }} reviews</span>
    </div>

    <el-table v-loading="loading" :data="rows">
      <el-table-column prop="package_title" label="Package" min-width="200" />
      <el-table-column prop="full_name" label="Customer" width="160" />
      <el-table-column label="Rating" width="150">
        <template #default="{ row }"><el-rate :model-value="row.rating" disabled size="small" /></template>
      </el-table-column>
      <el-table-column prop="comment" label="Comment" min-width="280" show-overflow-tooltip />
      <el-table-column label="Date" width="130">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="Actions" width="100" fixed="right">
        <template #default="{ row }">
          <el-button link type="danger" @click="remove(row)">Delete</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pager">
      <el-pagination
        v-model:current-page="page"
        :page-size="size"
        :total="total"
        layout="prev, pager, next, total"
        hide-on-single-page
        @current-change="load"
      />
    </div>
  </el-card>
</template>

<style scoped>
.filters {
  display: flex;
  gap: 12px;
}
</style>
