<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import dayjs from 'dayjs'
import { Timer } from '@element-plus/icons-vue'

const props = defineProps({
  createdAt: { type: String, required: true },
  minutes: { type: Number, default: 30 },
})

const now = ref(dayjs())
let timer = null
onMounted(() => {
  timer = setInterval(() => (now.value = dayjs()), 1000)
})
onBeforeUnmount(() => clearInterval(timer))

const left = computed(() => {
  const deadline = dayjs(props.createdAt).add(props.minutes, 'minute')
  return Math.max(0, deadline.diff(now.value, 'second'))
})

const text = computed(() => {
  const m = Math.floor(left.value / 60)
  const s = left.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})
</script>

<template>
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
.clock {
  font-size: 16px;
  font-variant-numeric: tabular-nums;
}
</style>
