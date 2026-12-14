<script setup>
import { Minus, Plus } from '@element-plus/icons-vue'

const value = defineModel({ type: Number, default: 1 })

defineProps({
  min: { type: Number, default: 1 },
  max: { type: Number, default: 9 },
})
</script>

<template>
  <div class="stepper">
    <button type="button" :disabled="value <= min" aria-label="Decrease" @click="value--">
      <el-icon><Minus /></el-icon>
    </button>
    <span class="value">{{ value }}</span>
    <button type="button" :disabled="value >= max" aria-label="Increase" @click="value++">
      <el-icon><Plus /></el-icon>
    </button>
  </div>
</template>

<style scoped>
.stepper {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
.stepper button {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid var(--tg-border);
  background: #fff;
  color: var(--tg-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
.stepper button:hover:not(:disabled) {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
}
.stepper button:disabled {
  color: #c0c6d0;
  cursor: not-allowed;
}
.value {
  min-width: 18px;
  text-align: center;
  font-size: 16px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
</style>
