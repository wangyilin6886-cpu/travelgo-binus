<!--
  BookingItems.vue —— 订单详情的明细部分：机票、酒店、套餐、旅客、付款记录五张表
  用法：<BookingItems :booking="booking" @review="goReview" />
  客户的订单详情页和后台的订单详情页都用它，两边显示的内容完全一样。
  唯一的区别：客户页面监听 review 事件，套餐那一行可以评价时显示「Write a review」按钮；
  后台页面不监听，按钮就不显示。
-->
<script setup>
import { OfficeBuilding, Suitcase, Tickets, User } from '@element-plus/icons-vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import { money, formatDate, formatTime, formatDateTime, nights } from '@/utils/format'

defineProps({
  // 订单详情对象，字段见 api/bookings.js 的 getBooking
  booking: { type: Object, required: true },
  // 是否显示评价按钮（客户页面传 true）
  reviewable: { type: Boolean, default: false },
})

// 声明这个组件会发出的事件：review 事件带上被评价的那一行套餐明细
const emit = defineEmits(['review'])

// 付款方式和付款结果的显示文字
const METHOD_LABELS = { card: 'Credit card', ewallet: 'E-wallet', transfer: 'Bank transfer' }
const PAYMENT_TAGS = { success: 'success', failed: 'danger', pending: 'warning' }
</script>

<template>
  <!-- 机票：订单里没有机票时整块不显示（v-if） -->
  <el-card v-if="booking.flights?.length" class="section" shadow="never">
    <!-- 每张卡片的标题前面加一个图标（card-title 的样式在 main.css） -->
    <template #header><span class="card-title"><el-icon><PlaneIcon /></el-icon>Flights</span></template>
    <!-- el-table：表格。:data 是一个数组，每个元素是一行；el-table-column 是一列，prop 是要显示的字段名 -->
    <el-table :data="booking.flights" size="small">
      <el-table-column label="Flight" min-width="150">
        <!-- #default="{ row }"：自定义这一列怎么显示，row 是当前这一行的数据 -->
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

  <!-- 酒店 -->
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

  <!-- 套餐 -->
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
      <!-- 评价按钮那一列：只有客户页面（reviewable）才有这一列 -->
      <el-table-column v-if="reviewable" label="" width="140" align="center" class-name="no-print">
        <template #default="{ row }">
          <el-button v-if="row.can_review" type="primary" link @click="emit('review', row)">
            Write a review
          </el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <!-- 旅客 -->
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

  <!-- 付款记录：一个订单可能先失败再成功，所以有多条 -->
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
