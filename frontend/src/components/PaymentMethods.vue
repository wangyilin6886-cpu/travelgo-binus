<!--
  PaymentMethods.vue —— 选付款方式：三张可以点选的卡片（信用卡、电子钱包、银行转账）
  用法：<PaymentMethods v-model="payment.method" />
  结账页和订单详情的付款弹窗都用它。三个值 card / ewallet / transfer 和后端 payments.method 一一对应。
  选中的卡片主色描边 + 浅蓝底。
-->
<script setup>
import { CreditCard, Iphone, Money } from '@element-plus/icons-vue'

// v-model 绑定的值：选中的付款方式
const method = defineModel({ type: String, default: 'card' })

const METHODS = [
  { value: 'card', label: 'Credit card', hint: 'Pay with your debit or credit card', icon: CreditCard },
  { value: 'ewallet', label: 'E-wallet', hint: 'Pay from your phone', icon: Iphone },
  { value: 'transfer', label: 'Bank transfer', hint: 'Transfer from your bank account', icon: Money },
]
</script>

<template>
  <!-- role / aria-checked：告诉读屏软件这是一组单选项，哪个被选中了 -->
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
/* 选中后卡片变成浅蓝底，图标的浅蓝圆底会「消失」，换成白底 */
.method.active .icon-circle {
  background: #fff;
}
@media (max-width: 640px) {
  .methods {
    grid-template-columns: 1fr;
  }
}
</style>
