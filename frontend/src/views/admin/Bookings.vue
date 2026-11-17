<!--
  Bookings.vue —— 订单管理（地址 /admin/bookings）
  按状态、下单日期范围、关键字（订单号或客户名）筛选；表格列出订单，分页；
  点击一行进入订单详情（/admin/bookings/:id）；Export CSV 按当前筛选条件导出全部符合的订单。
-->
<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Search, Download } from '@element-plus/icons-vue'
import StatusTag from '@/components/StatusTag.vue'
import { adminBookings, downloadBookingsCsv } from '@/api/admin'
import { money, formatDateTime, ITEM_LABELS } from '@/utils/format'

const router = useRouter()

const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const loading = ref(false)
const exporting = ref(false)

// 筛选条件；dates 是日期范围选择器的值 [开始, 结束]
const filters = reactive({ status: null, dates: [], q: '' })

// 把筛选条件转成接口参数（导出和列表共用）；没填的不传
function params() {
  return {
    status: filters.status || undefined,
    date_from: filters.dates?.[0] || undefined,
    date_to: filters.dates?.[1] || undefined,
    q: filters.q.trim() || undefined,
  }
}

async function load() {
  loading.value = true
  try {
    const data = await adminBookings({ ...params(), page: page.value, size })
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}
onMounted(load)

function search() {
  page.value = 1
  load()
}

async function exportCsv() {
  exporting.value = true
  try {
    await downloadBookingsCsv(params())
  } finally {
    exporting.value = false
  }
}
</script>

<template>
  <el-card shadow="never">
    <div class="toolbar">
      <el-form inline class="filters" @submit.prevent="search">
        <el-form-item>
          <el-select v-model="filters.status" placeholder="Any status" clearable style="width: 160px">
            <el-option label="Pending payment" value="pending" />
            <el-option label="Confirmed" value="confirmed" />
            <el-option label="Completed" value="completed" />
            <el-option label="Cancelled" value="cancelled" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-date-picker
            v-model="filters.dates"
            type="daterange"
            value-format="YYYY-MM-DD"
            start-placeholder="Booked from"
            end-placeholder="to"
            style="width: 260px"
          />
        </el-form-item>
        <el-form-item>
          <el-input v-model="filters.q" placeholder="Booking code or customer" clearable style="width: 220px" />
        </el-form-item>
        <el-form-item>
          <el-button :icon="Search" native-type="submit">Search</el-button>
        </el-form-item>
      </el-form>
      <el-button :icon="Download" :loading="exporting" @click="exportCsv">Export CSV</el-button>
    </div>

    <el-table v-loading="loading" :data="rows" class="clickable" @row-click="(row) => router.push(`/admin/bookings/${row.booking_id}`)">
      <el-table-column prop="booking_code" label="Booking" min-width="170" />
      <el-table-column label="Customer" min-width="200">
        <template #default="{ row }">
          <div>{{ row.customer_name }}</div>
          <div class="muted">{{ row.customer_email }}</div>
        </template>
      </el-table-column>
      <el-table-column label="Items" min-width="180">
        <template #default="{ row }">
          <el-tag v-for="t in row.item_types" :key="t" size="small" type="info" class="tag">{{ ITEM_LABELS[t] || t }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="Status" width="150">
        <template #default="{ row }"><StatusTag :status="row.status" /></template>
      </el-table-column>
      <el-table-column label="Total" width="150" align="right">
        <template #default="{ row }">{{ money(row.total_amount) }}</template>
      </el-table-column>
      <el-table-column label="Booked" min-width="180">
        <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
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
.filters .el-form-item {
  margin-bottom: 0;
}
.tag {
  margin-right: 4px;
}
.clickable :deep(.el-table__row) {
  cursor: pointer;
}
</style>
