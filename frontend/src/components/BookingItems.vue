<script setup>
import { OfficeBuilding, Suitcase, Tickets, User } from '@element-plus/icons-vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import { money, formatDate, formatTime, formatDateTime, nights } from '@/utils/format'

defineProps({
  booking: { type: Object, required: true },
  reviewable: { type: Boolean, default: false },
})

const emit = defineEmits(['review'])

const METHOD_LABELS = { card: 'Credit card', ewallet: 'E-wallet', transfer: 'Bank transfer' }
const PAYMENT_TAGS = { success: 'success', failed: 'danger', pending: 'warning' }
</script>

<template>
  <el-card v-if="booking.flights?.length" class="section" shadow="never">
    <template #header><span class="card-title"><el-icon><PlaneIcon /></el-icon>Flights</span></template>
    <el-table :data="booking.flights" size="small">
      <el-table-column label="Flight" min-width="150">
        <template #default="{ row }">{{ row.airline }} · {{ row.flight_no }}</template>
      </el-table-column>
      <el-table-column label="Route" width="120">
        <template #default="{ row }">{{ row.origin }} → {{ row.destination }}</template>
      </el-table-column>
      <el-table-column label="Departure" min-width="150">
        <template #default="{ row }">{{ formatTime(row.depart_time) }}</template>
      </el-table-column>
      <el-table-column label="Arrival" min-width="150">
        <template #default="{ row }">{{ formatTime(row.arrive_time) }}</template>
      </el-table-column>
      <el-table-column prop="num_passengers" label="Passengers" width="100" align="center" />
      <el-table-column label="Subtotal" width="150" align="right">
        <template #default="{ row }">{{ money(row.subtotal) }}</template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-card v-if="booking.hotels?.length" class="section" shadow="never">
    <template #header><span class="card-title"><el-icon><OfficeBuilding /></el-icon>Hotels</span></template>
    <el-table :data="booking.hotels" size="small">
      <el-table-column label="Hotel" min-width="200">
        <template #default="{ row }">{{ row.hotel_name }} · {{ row.room_type }}</template>
      </el-table-column>
      <el-table-column label="Check-in" width="130">
        <template #default="{ row }">{{ formatDate(row.check_in) }}</template>
      </el-table-column>
      <el-table-column label="Check-out" width="130">
        <template #default="{ row }">{{ formatDate(row.check_out) }}</template>
      </el-table-column>
      <el-table-column label="Nights" width="80" align="center">
        <template #default="{ row }">{{ nights(row.check_in, row.check_out) }}</template>
      </el-table-column>
      <el-table-column prop="num_rooms" label="Rooms" width="80" align="center" />
      <el-table-column label="Subtotal" width="150" align="right">
        <template #default="{ row }">{{ money(row.subtotal) }}</template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-card v-if="booking.packages?.length" class="section" shadow="never">
    <template #header><span class="card-title"><el-icon><Suitcase /></el-icon>Tour packages</span></template>
    <el-table :data="booking.packages" size="small">
      <el-table-column prop="title" label="Package" min-width="200" />
      <el-table-column label="Dates" min-width="200">
        <template #default="{ row }">{{ formatDate(row.start_date) }} – {{ formatDate(row.end_date) }}</template>
      </el-table-column>
      <el-table-column prop="num_people" label="People" width="80" align="center" />
      <el-table-column label="Subtotal" width="150" align="right">
        <template #default="{ row }">{{ money(row.subtotal) }}</template>
      </el-table-column>
      <el-table-column v-if="reviewable" label="" width="140" align="center" class-name="no-print">
        <template #default="{ row }">
          <el-button v-if="row.can_review" type="primary" link @click="emit('review', row)">
            Write a review
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-card class="section" shadow="never">
    <template #header><span class="card-title"><el-icon><User /></el-icon>Travelers</span></template>
    <el-table :data="booking.travelers || []" size="small">
      <el-table-column type="index" label="#" width="50" />
      <el-table-column prop="full_name" label="Full name" min-width="180" />
      <el-table-column prop="passport_no" label="Passport" width="160" />
      <el-table-column label="Date of birth" width="150">
        <template #default="{ row }">{{ formatDate(row.date_of_birth) }}</template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-card class="section" shadow="never">
    <template #header><span class="card-title"><el-icon><Tickets /></el-icon>Payments</span></template>
    <el-table :data="booking.payments || []" size="small" empty-text="No payments yet">
      <el-table-column label="Time" min-width="180">
        <template #default="{ row }">{{ formatDateTime(row.paid_at) }}</template>
      </el-table-column>
      <el-table-column label="Method" width="150">
        <template #default="{ row }">{{ METHOD_LABELS[row.method] || row.method }}</template>
      </el-table-column>
      <el-table-column label="Result" width="120">
        <template #default="{ row }">
          <el-tag :type="PAYMENT_TAGS[row.status]" size="small">{{ row.status }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="Amount" width="150" align="right">
        <template #default="{ row }">{{ money(row.amount) }}</template>
      </el-table-column>
    </el-table>
  </el-card>
</template>
