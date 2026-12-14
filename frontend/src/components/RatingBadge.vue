<script setup>
import { computed } from 'vue'
import { plural, ratingLabel } from '@/utils/format'

const props = defineProps({
  rating: { type: [Number, String], default: 0 },
  count: { type: Number, default: 0 },
  compact: { type: Boolean, default: false },
})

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
