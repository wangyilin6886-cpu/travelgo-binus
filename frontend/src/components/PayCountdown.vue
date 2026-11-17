<!--
  PayCountdown.vue —— 待付款订单的付款倒计时：「Complete payment within 29:41 …」
  用法：<PayCountdown :created-at="booking.created_at" />
  对应数据库事件 ev_cancel_unpaid_bookings：下单超过 30 分钟还没付款的订单会被自动取消，座位和名额还回去。
  所以截止时间 = 下单时间 + 30 分钟，这里每秒刷新一次剩余时间。
  事件每 5 分钟才执行一次，所以时间到了以后，订单最多还要再过 5 分钟才真的变成 cancelled；
  倒计时归零后的提示写的是「会被自动取消」，而不是「已经取消」。
  剩下不到 5 分钟时变成红色，提醒客户抓紧。
-->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import dayjs from 'dayjs'
import { Timer } from '@element-plus/icons-vue'

const props = defineProps({
  createdAt: { type: String, required: true }, // 下单时间，后端返回的 '2026-10-28T13:05:00'
  minutes: { type: Number, default: 30 },      // 多少分钟内要付款，和事件里的 INTERVAL 30 MINUTE 一致
})

// now 每秒更新一次；下面的 left 依赖它，所以也每秒重新算一次，页面上的数字就会走
const now = ref(dayjs())
let timer = null
// 组件显示出来时开始计时；setInterval(函数, 1000)：每 1000 毫秒执行一次
onMounted(() => {
  timer = setInterval(() => (now.value = dayjs()), 1000)
})
// 组件被移除时（比如离开页面）一定要停掉计时器，否则它会一直在后台跑
onBeforeUnmount(() => clearInterval(timer))

// 还剩多少秒；已经过了截止时间就是 0
const left = computed(() => {
  const deadline = dayjs(props.createdAt).add(props.minutes, 'minute')
  return Math.max(0, deadline.diff(now.value, 'second'))
})

// 秒数 → 「29:05」：分钟是 left ÷ 60 取整，秒是余数；padStart(2, '0') 不足两位时前面补 0
const text = computed(() => {
  const m = Math.floor(left.value / 60)
  const s = left.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})
</script>

<template>
  <!-- urgent：不到 5 分钟（300 秒）时变红 -->
  <div class="countdown" :class="{ urgent: left < 300 }">
    <el-icon :size="20"><Timer /></el-icon>
    <span v-if="left > 0">
      Complete payment within <strong class="clock">{{ text }}</strong> to keep your seats, rooms and tour slots.
    </span>
    <span v-else>Payment time is up. This booking will be cancelled automatically.</span>
  </div>
</template>

<style scoped>
.countdown {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border-radius: var(--tg-radius-sm);
  background: var(--tg-warning-soft);
  color: #9a5b00;
  font-size: 14px;
}
.countdown.urgent {
  background: var(--tg-danger-soft);
  color: var(--tg-danger);
}
/* 倒计时数字：等宽数字，走动时宽度不变，旁边的字不会跟着抖 */
.clock {
  font-size: 16px;
  font-variant-numeric: tabular-nums;
}
</style>
