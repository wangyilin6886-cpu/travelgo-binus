<script setup>
import { CreditCard, Iphone, Money } from '@element-plus/icons-vue'

const method = defineModel({ type: String, default: 'card' })

const METHODS = [
  { value: 'card', label: 'Credit card', hint: 'Pay with your debit or credit card', icon: CreditCard },
  { value: 'ewallet', label: 'E-wallet', hint: 'Pay from your phone', icon: Iphone },
  { value: 'transfer', label: 'Bank transfer', hint: 'Transfer from your bank account', icon: Money },
]
</script>

<template>
  <div class="methods" role="radiogroup" aria-label="Payment method">
    <button
      v-for="m in METHODS"
      :key="m.value"
      type="button"
      role="radio"
      :aria-checked="method === m.value"
      class="method"
      :class="{ active: method === m.value }"
      @click="method = m.value"
    >
      <span class="icon-circle"><el-icon><component :is="m.icon" /></el-icon></span>
      <strong>{{ m.label }}</strong>
      <span class="muted small">{{ m.hint }}</span>
    </button>
  </div>
</template>

<style scoped>
.methods {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.method {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 6px;
  padding: 16px;
  border: 1px solid var(--tg-border);
  border-radius: var(--tg-radius);
  background: #fff;
  color: var(--tg-text);
  text-align: left;
  cursor: pointer;
  transition: all 0.15s;
}
.method:hover {
  border-color: var(--el-color-primary-light-5);
}
.method.active {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
  box-shadow: 0 0 0 3px rgba(10, 108, 255, 0.12);
}
.method.active .icon-circle {
  background: #fff;
}
@media (max-width: 640px) {
  .methods {
    grid-template-columns: 1fr;
  }
}
</style>
