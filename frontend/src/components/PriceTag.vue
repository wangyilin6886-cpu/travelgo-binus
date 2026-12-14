<script setup>
import { amount } from '@/utils/format'

defineProps({
  value: { type: [Number, String], default: 0 },
  prefix: { type: String, default: '' },
  unit: { type: String, default: '' },
  size: { type: String, default: 'md' },
})
</script>

<template>
  <span class="price-tag" :class="size">
    <span v-if="prefix" class="small-text">{{ prefix }}</span>
    <span class="number"><span class="currency">Rp</span>{{ amount(value) }}</span>
    <span v-if="unit" class="small-text">{{ unit }}</span>
  </span>
</template>

<style scoped>
.price-tag {
  display: inline-flex;
  align-items: baseline;
  gap: 4px;
  white-space: nowrap;
}
.small-text {
  font-size: 12px;
  color: var(--tg-text-secondary);
  font-weight: 500;
}
.number {
  color: var(--tg-accent);
  font-weight: 800;
  letter-spacing: -0.01em;
  font-variant-numeric: tabular-nums;
}
.currency {
  font-size: 0.65em;
  margin-right: 2px;
  font-weight: 700;
}
.sm .number {
  font-size: 15px;
}
.md .number {
  font-size: 18px;
}
.lg .number {
  font-size: 24px;
}
</style>
