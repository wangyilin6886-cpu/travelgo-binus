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
const working = ref(false)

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
