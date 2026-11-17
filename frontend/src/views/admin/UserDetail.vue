<!--
  UserDetail.vue —— 用户详情（地址 /admin/users/:id）
  上面是用户信息（姓名、邮箱、电话、角色、注册时间、是否启用），
  下面是这个用户的全部订单，点击一行进入订单详情。
-->
<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import StatusTag from '@/components/StatusTag.vue'
import { adminUser } from '@/api/admin'
import { money, formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const user = ref(null)
const loading = ref(true)

onMounted(async () => {
  try {
    user.value = await adminUser(route.params.id)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <div v-loading="loading">
    <div class="toolbar">
      <el-button link @click="router.push('/admin/users')">‹ Back to users</el-button>
    </div>

    <template v-if="user">
      <el-card shadow="never" class="section">
        <el-descriptions :title="user.full_name" :column="3" border>
          <el-descriptions-item label="Email">{{ user.email }}</el-descriptions-item>
          <el-descriptions-item label="Phone">{{ user.phone || '-' }}</el-descriptions-item>
          <el-descriptions-item label="Role">{{ user.role }}</el-descriptions-item>
          <el-descriptions-item label="Registered">{{ formatDateTime(user.created_at) }}</el-descriptions-item>
          <el-descriptions-item label="Status">
            <el-tag :type="user.is_active ? 'success' : 'info'" size="small">{{ user.is_active ? 'Active' : 'Disabled' }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="Bookings">{{ user.bookings.length }}</el-descriptions-item>
        </el-descriptions>
      </el-card>

      <el-card shadow="never">
        <template #header><strong>Booking history</strong></template>
        <el-table
          :data="user.bookings"
          empty-text="No bookings"
          class="clickable"
          @row-click="(row) => router.push(`/admin/bookings/${row.booking_id}`)"
        >
          <el-table-column prop="booking_code" label="Booking" min-width="170" />
          <el-table-column label="Booked" min-width="180">
            <template #default="{ row }">{{ formatDateTime(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="Status" width="150">
            <template #default="{ row }"><StatusTag :status="row.status" /></template>
          </el-table-column>
          <el-table-column label="Total" width="160" align="right">
            <template #default="{ row }">{{ money(row.total_amount) }}</template>
          </el-table-column>
        </el-table>
      </el-card>
    </template>

    <el-empty v-else-if="!loading" description="User not found" />
  </div>
</template>

<style scoped>
.clickable :deep(.el-table__row) {
  cursor: pointer;
}
</style>
