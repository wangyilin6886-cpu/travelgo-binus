<!--
  BookingDetail.vue（后台）—— 订单详情（地址 /admin/bookings/:id）
  上面是订单头和客户信息，下面是明细（组件 BookingItems，和客户看到的一样）。
  按钮只显示订单状态图允许的操作：
    pending   → Confirm（改成 confirmed）、Cancel
    confirmed → Mark completed（改成 completed）、Cancel
    completed / cancelled → 没有操作
  确认和完成调 PATCH 改状态；取消调和客户一样的 cancel 接口（存储过程），管理员不受行程开始的限制。
  状态变化是否合法、取消后归还座位，都由数据库触发器保证。
-->
<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import StatusTag from '@/components/StatusTag.vue'
import BookingItems from '@/components/BookingItems.vue'
import { adminBooking, setBookingStatus } from '@/api/admin'
import { cancelBooking } from '@/api/bookings'
import { money, formatDateTime } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const booking = ref(null)
const loading = ref(true)
const working = ref(false)   // 正在执行操作，按钮转圈

async function load() {
  loading.value = true
  try {
    booking.value = await adminBooking(route.params.id)
  } catch {
    booking.value = null
  } finally {
    loading.value = false
  }
}
onMounted(load)

// 执行一个操作：先确认，再调接口，成功后重新加载
async function act(message, action) {
  try {
    await ElMessageBox.confirm(message, 'Please confirm', { type: 'warning' })
  } catch {
    return
  }
  working.value = true
  try {
    await action()
    ElMessage.success('Done')
    await load()
  } catch {
    // http.js 已提示（例如状态不允许这样变）
  } finally {
    working.value = false
  }
}

const confirmBooking = () =>
  act('Mark this booking as confirmed (paid)?', () => setBookingStatus(booking.value.booking_id, 'confirmed'))
const completeBooking = () =>
  act('Mark this booking as completed? The customer can then review its packages.', () =>
    setBookingStatus(booking.value.booking_id, 'completed'),
  )
const cancel = () =>
  act('Cancel this booking? Seats and slots will be released.', () => cancelBooking(booking.value.booking_id))
</script>

<template>
  <div v-loading="loading">
    <div class="toolbar">
      <el-button link @click="router.push('/admin/bookings')">‹ Back to bookings</el-button>
    </div>

    <template v-if="booking">
      <el-card shadow="never" class="section">
        <div class="head">
          <div>
            <div class="code">
              <h2>{{ booking.booking_code }}</h2>
              <StatusTag :status="booking.status" />
            </div>
            <div class="muted">Booked {{ formatDateTime(booking.created_at) }}</div>
          </div>
          <div class="total">
            <span class="muted">Total</span>
            <span class="price big">{{ money(booking.total_amount) }}</span>
          </div>
        </div>

        <!-- el-descriptions：「标签：内容」的信息列表，这里显示客户信息；点名字进入用户详情 -->
        <el-descriptions :column="3" border class="customer" title="Customer">
          <el-descriptions-item label="Name">
            <RouterLink :to="`/admin/users/${booking.customer.user_id}`">{{ booking.customer.full_name }}</RouterLink>
          </el-descriptions-item>
          <el-descriptions-item label="Email">{{ booking.customer.email }}</el-descriptions-item>
          <el-descriptions-item label="Phone">{{ booking.customer.phone || '-' }}</el-descriptions-item>
        </el-descriptions>

        <div class="actions">
          <el-button v-if="booking.status === 'pending'" type="success" :loading="working" @click="confirmBooking">Confirm</el-button>
          <el-button v-if="booking.status === 'confirmed'" type="primary" :loading="working" @click="completeBooking">Mark completed</el-button>
          <el-button v-if="['pending', 'confirmed'].includes(booking.status)" type="danger" plain :loading="working" @click="cancel">
            Cancel booking
          </el-button>
          <span v-if="['completed', 'cancelled'].includes(booking.status)" class="muted">No further actions for this booking.</span>
        </div>
      </el-card>

      <BookingItems :booking="booking" />
    </template>

    <el-empty v-else-if="!loading" description="Booking not found" />
  </div>
</template>

<style scoped>
.head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}
.code {
  display: flex;
  align-items: center;
  gap: 12px;
}
.code h2 {
  margin: 0;
}
.total {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}
.big {
  font-size: 22px;
}
.customer {
  margin-top: 16px;
}
.actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 16px;
}
</style>
