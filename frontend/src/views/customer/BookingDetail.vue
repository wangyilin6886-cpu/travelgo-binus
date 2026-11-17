<!--
  BookingDetail.vue —— 订单详情（地址 /my-bookings/6，需要登录，只能看自己的订单）
  上面是订单头：订单号、状态、下单时间、总额；下面一条进度（Booked → Paid → Trip completed，
    对应订单状态 pending → confirmed → completed，已取消的订单换成一行红色提示）；
    待付款时显示 30 分钟付款倒计时；以及按钮：
    Pay now（待付款时）、Cancel booking（后端返回 can_cancel 为 true 时）、Print（打印确认单）；
  下面是明细（组件 BookingItems）：机票、酒店、套餐、旅客、付款记录；
  已完成的套餐、且还没评过的，套餐那一行有「Write a review」按钮。
  付款成功页也是这个页面（结账页付款成功后跳过来）。
-->
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, Check, CircleClose, Lock, Printer } from '@element-plus/icons-vue'
import StatusTag from '@/components/StatusTag.vue'
import BookingItems from '@/components/BookingItems.vue'
import PayCountdown from '@/components/PayCountdown.vue'
import PaymentMethods from '@/components/PaymentMethods.vue'
import PriceTag from '@/components/PriceTag.vue'
import { getBooking, payBooking, cancelBooking } from '@/api/bookings'
import { formatDateTime, money } from '@/utils/format'

const route = useRoute()
const router = useRouter()

const booking = ref(null)
const loading = ref(true)

// 付款弹窗
const payDialog = ref(false)
const payment = reactive({ method: 'card', simulateFailure: false })
const paying = ref(false)

// 进度条的三步，以及订单状态走到了第几步（0 起算）：
// pending 只完成了下单；confirmed 完成了付款；completed 三步全部完成
const PROGRESS = ['Booked', 'Paid', 'Trip completed']
const progress = computed(() => ({ pending: 0, confirmed: 1, completed: 2 })[booking.value?.status] ?? -1)

async function load() {
  loading.value = true
  try {
    booking.value = await getBooking(route.params.id)
  } catch {
    booking.value = null
  } finally {
    loading.value = false
  }
}
onMounted(load)

// 在弹窗里点 Pay
async function pay() {
  paying.value = true
  try {
    const result = await payBooking(booking.value.booking_id, payment.method, payment.simulateFailure ? 'failed' : 'success')
    if (result.status === 'confirmed') {
      ElMessage.success('Payment successful. Your booking is confirmed.')
      payDialog.value = false
    } else {
      ElMessage.error('Payment failed. Please try again.')
    }
    await load() // 重新加载，显示新的状态和付款记录
  } catch {
    // http.js 已经弹出原因（例如订单已经超时被取消）
  } finally {
    paying.value = false
  }
}

// 取消订单：先确认，再调后端（存储过程检查归属、状态、行程是否已开始）
async function cancel() {
  try {
    await ElMessageBox.confirm(
      'Cancel this booking? Your seats and slots will be released. This cannot be undone.',
      'Cancel booking',
      { confirmButtonText: 'Cancel booking', cancelButtonText: 'Keep booking', type: 'warning' },
    )
  } catch {
    return
  }
  try {
    await cancelBooking(booking.value.booking_id)
    ElMessage.success('Booking cancelled')
    await load()
  } catch {
    // http.js 已经弹出原因
  }
}

// 打印确认单：浏览器自带的打印；带 no-print 类的导航栏和按钮不会被打印
function print() {
  window.print()
}

// 点了套餐那一行的「Write a review」
function review(item) {
  router.push(`/my-bookings/${booking.value.booking_id}/review/${item.package_id}`)
}
</script>

<template>
  <div class="page">
    <RouterLink to="/my-bookings" class="back no-print"><el-icon><ArrowLeft /></el-icon>Back to my bookings</RouterLink>

    <div v-if="loading" class="skeleton head-skeleton" />

    <template v-else-if="booking">
      <section class="head surface section">
        <div class="head-top">
          <div>
            <span class="muted">Booking</span>
            <div class="code">
              <h1>{{ booking.booking_code }}</h1>
              <StatusTag :status="booking.status" />
            </div>
            <div class="muted">Booked {{ formatDateTime(booking.created_at) }}</div>
          </div>
          <div class="total">
            <span class="muted">Total</span>
            <PriceTag :value="booking.total_amount" size="lg" />
          </div>
        </div>

        <!-- 进度条：已取消的订单不显示进度，显示一行红色提示 -->
        <div v-if="booking.status === 'cancelled'" class="cancelled">
          <el-icon><CircleClose /></el-icon>This booking was cancelled. Its seats and tour slots have been released.
        </div>
        <ol v-else class="progress">
          <!-- done：这一步做完了（圆点打勾）；line-done：下一步也做完了，后面那段连线才变成主色 -->
          <li v-for="(p, i) in PROGRESS" :key="p" :class="{ done: i <= progress, 'line-done': i < progress }">
            <span class="dot"><el-icon v-if="i <= progress"><Check /></el-icon></span>
            <span>{{ p }}</span>
          </li>
        </ol>

        <PayCountdown v-if="booking.status === 'pending'" :created-at="booking.created_at" class="countdown" />

        <div class="actions no-print">
          <el-button v-if="booking.status === 'pending'" type="primary" round :icon="Lock" @click="payDialog = true">
            Pay now
          </el-button>
          <el-button v-if="booking.can_cancel" type="danger" plain round @click="cancel">Cancel booking</el-button>
          <el-button round :icon="Printer" @click="print">Print confirmation</el-button>
        </div>
      </section>

      <!-- 明细；reviewable 打开评价按钮，@review 接收被点的那一行 -->
      <BookingItems :booking="booking" reviewable @review="review" />
    </template>

    <el-empty v-else description="Booking not found" />

    <!-- 付款弹窗：v-model 控制显示和关闭 -->
    <el-dialog v-model="payDialog" title="Pay for your booking" width="560px">
      <p class="amount-line">Amount <strong class="price">{{ money(booking?.total_amount) }}</strong></p>
      <PaymentMethods v-model="payment.method" />
      <div class="simulate">
        <el-switch v-model="payment.simulateFailure" />
        <span>Simulate a failed payment <span class="muted">(demo)</span></span>
      </div>
      <!-- #footer：弹窗底部的按钮区 -->
      <template #footer>
        <el-button round @click="payDialog = false">Close</el-button>
        <el-button type="primary" round :icon="Lock" :loading="paying" @click="pay">Pay</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.back {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-bottom: 14px;
  font-weight: 600;
}
.head-skeleton {
  height: 220px;
}
.head {
  padding: 22px 24px;
}
.head-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  flex-wrap: wrap;
}
.code {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}
.code h1 {
  margin: 2px 0;
  font-size: 26px;
  font-weight: 800;
  letter-spacing: -0.01em;
}
.total {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}

/* 进度条：三个圆点用线连起来，走到的部分变成主色 */
.progress {
  list-style: none;
  margin: 22px 0 0;
  padding: 0;
  display: flex;
}
.progress li {
  flex: 1;
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--tg-text-light);
  font-weight: 600;
  font-size: 13px;
}
.progress li:last-child {
  flex: 0 0 auto;
}
.progress li:not(:last-child)::after {
  content: '';
  flex: 1;
  height: 2px;
  margin: 0 10px;
  background: var(--tg-border);
}
.progress li.done {
  color: var(--tg-text);
}
.progress li.line-done::after {
  background: var(--tg-primary);
}
.dot {
  width: 22px;
  height: 22px;
  flex-shrink: 0;
  border-radius: 50%;
  border: 2px solid var(--tg-border);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}
.progress li.done .dot {
  border-color: transparent;
  background: var(--tg-gradient);
  color: #fff;
}
.cancelled {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 18px;
  padding: 12px 14px;
  border-radius: var(--tg-radius-sm);
  background: var(--tg-danger-soft);
  color: var(--tg-danger);
  font-weight: 600;
}
.countdown {
  margin-top: 16px;
}
.actions {
  margin-top: 18px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.amount-line {
  margin: 0 0 14px;
  font-size: 15px;
}
.simulate {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 16px;
}
</style>
