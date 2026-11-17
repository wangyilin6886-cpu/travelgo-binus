<!--
  AirlineBadge.vue —— 航空公司徽章：彩色圆形里写二字码（GA、JL……）
  用法：<AirlineBadge code="GA" />
  我们没有各家航空公司的 logo 图片，用二字码代替：每家公司一个固定颜色，列表里一眼能分出是哪家。
  颜色根据二字码算出来（和 CoverImage 的渐变色同一个思路），同一家公司每次颜色都一样，
  后台新增航空公司也不用改代码。
-->
<script setup>
import { computed } from 'vue'

const props = defineProps({
  code: { type: String, default: '' },  // 航空公司二字码
  size: { type: Number, default: 42 },   // 圆的直径（像素）
})

// 把二字码的每个字符算成一个数，再换成色相 0–359：GA 和 JL 得到不同的颜色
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
  flex-shrink: 0; /* 放在 flex 布局里时不被挤扁 */
  border-radius: 12px;
  color: #fff;
  font-size: 14px;
  font-weight: 800;
  letter-spacing: 0.02em;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.2);
}
</style>
