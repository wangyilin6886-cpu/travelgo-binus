<!--
  CoverImage.vue —— 封面图（目的地、酒店、套餐卡片和详情页顶部用）
  用法：<CoverImage :src="hotel.image_url" :text="hotel.name" height="180px" />
  有图片地址就显示图片；没有（测试数据里都没有图片）或者图片加载失败，
  就显示一块渐变色背景，上面写着 text，页面不会出现破图。
  渐变色根据 text 算出来，同一个名字每次颜色都一样，不同的名字颜色不同。
-->
<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  src: { type: String, default: '' },        // 图片地址，可以为空
  text: { type: String, default: '' },       // 没有图片时显示的文字，通常是城市名、酒店名
  height: { type: String, default: '160px' },
})

// 图片加载失败时设为 true，改为显示渐变背景
const failed = ref(false)

// 用 text 的每个字符算一个数字，再换成色相（0–359），得到一个固定的颜色
const gradient = computed(() => {
  let hash = 0
  for (const ch of props.text) hash = (hash * 31 + ch.charCodeAt(0)) % 360
  return `linear-gradient(135deg, hsl(${hash}, 60%, 55%), hsl(${(hash + 40) % 360}, 65%, 45%))`
})
</script>

<template>
  <div class="cover" :style="{ height }">
    <img v-if="src && !failed" :src="src" :alt="text" @error="failed = true" />
    <div v-else class="placeholder" :style="{ background: gradient }">{{ text }}</div>
  </div>
</template>

<style scoped>
.cover {
  width: 100%;
  overflow: hidden;
  background: #eee;
}
/* object-fit: cover：图片按比例缩放铺满整个区域，多出来的部分裁掉，不会变形。
   transition：放大缩小时有 0.5 秒的过渡。卡片悬停时外面的样式会把图片放大一点，这里让它慢慢变，不是一下跳过去 */
.cover img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.5s ease;
}
.placeholder {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 20px;
  font-weight: 600;
  text-align: center;
  padding: 0 12px;
  text-shadow: 0 1px 3px rgba(0, 0, 0, 0.25);
}
</style>
