<script setup>
import { computed } from 'vue'

const props = defineProps({
  code: { type: String, default: '' },
  size: { type: Number, default: 42 },
})

const background = computed(() => {
  let hash = 0
  for (const ch of props.code) hash = (hash * 37 + ch.charCodeAt(0)) % 360
  return `linear-gradient(135deg, hsl(${hash}, 70%, 52%), hsl(${(hash + 30) % 360}, 75%, 40%))`
})
</script>

<template>
  <span class="airline-badge" :style="{ background, width: `${size}px`, height: `${size}px` }">{{ code }}</span>
</template>

<style scoped>
.airline-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  border-radius: 12px;
  color: #fff;
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0.02em;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.2);
}
</style>
