<!--
  RatingBadge.vue —— 评分徽章：「[4.8] Excellent · 12 reviews」
  用法：<RatingBadge :rating="pkg.avg_rating" :count="pkg.review_count" />
  学携程「4.9 超棒 2413条点评」：蓝底白字的分数块 + 一句评语 + 评价条数，比一排小星星更醒目、更好读。
  没有评价时显示「New · no reviews yet」。
  注意它显示的是「客人打的分」；酒店的「几星级」是酒店档次，仍然用星星表示，两者不要混用。
-->
<script setup>
import { computed } from 'vue'
import { plural, ratingLabel } from '@/utils/format'

const props = defineProps({
  rating: { type: [Number, String], default: 0 }, // 平均分，0–5
  count: { type: Number, default: 0 },            // 评价条数
  compact: { type: Boolean, default: false },     // true 时只显示分数和评语，不显示条数（地方小的时候用）
})

// 分数统一显示一位小数：5 → 5.0，4.25 → 4.3
const score = computed(() => Number(props.rating).toFixed(1))
</script>

<template>
  <span class="rating-badge">
    <template v-if="count">
      <span class="score">{{ score }}</span>
      <span class="label">{{ ratingLabel(rating) }}</span>
      <span v-if="!compact" class="count">· {{ plural(count, 'review') }}</span>
    </template>
    <span v-else class="new">New · no reviews yet</span>
  </span>
</template>

<style scoped>
.rating-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  white-space: nowrap;
}
/* 分数块：主色底、白字、左下角不圆（像一个小对话框，携程同款） */
.score {
  background: var(--tg-primary);
  color: #fff;
  font-weight: 800;
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 6px 6px 6px 2px;
}
.label {
  color: var(--tg-primary);
  font-weight: 700;
}
.count,
.new {
  color: var(--tg-text-secondary);
}
</style>
