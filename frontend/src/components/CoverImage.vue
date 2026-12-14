<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  src: { type: String, default: '' },
  text: { type: String, default: '' },
  height: { type: String, default: '160px' },
})

const failed = ref(false)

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
