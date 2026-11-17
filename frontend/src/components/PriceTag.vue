<!--
  PriceTag.vue —— 价格显示：「from Rp 4.800.000 / person」
  用法：<PriceTag :value="pkg.base_price" prefix="from" unit="/ person" size="lg" />
  学携程「¥664起」的排法：数字大、粗、橙红色；前面的 from 和 Rp、后面的单位都写小、写灰，
  一眼先看到数字。套餐卡片、机票、酒店、详情页、结账页的价格都用它，全站一个样子。
-->
<script setup>
import { amount } from '@/utils/format'

defineProps({
  value: { type: [Number, String], default: 0 }, // 金额（后端返回的数字）
  prefix: { type: String, default: '' },          // 数字前面的小字，如 'from'；不传就不显示
  unit: { type: String, default: '' },            // 数字后面的小字，如 '/ person'、'/ night'
  size: { type: String, default: 'md' },          // 大小：'sm' 列表里用、'md' 卡片用、'lg' 详情页和结果页用
})
</script>

<template>
  <!-- :class="size"：根据 size 加上 sm / md / lg 类，下面的样式按类调整字号 -->
  <span class="price-tag" :class="size">
    <span v-if="prefix" class="small-text">{{ prefix }}</span>
    <span class="number"><span class="currency">Rp</span>{{ amount(value) }}</span>
    <span v-if="unit" class="small-text">{{ unit }}</span>
  </span>
</template>

<style scoped>
/* 所有部分排成一行，按文字基线对齐（大小不同的字底部对齐，看起来才整齐） */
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
  /* 等宽数字：每个数字一样宽，上下几行价格的位数能对齐 */
  font-variant-numeric: tabular-nums;
}
.currency {
  font-size: 0.65em; /* em 是相对当前字号：Rp 永远是数字的 65% 大小 */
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
