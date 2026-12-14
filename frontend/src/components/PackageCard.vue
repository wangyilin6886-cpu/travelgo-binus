<script setup>
import { ArrowRight, Location, User } from '@element-plus/icons-vue'
import CoverImage from '@/components/CoverImage.vue'
import PriceTag from '@/components/PriceTag.vue'
import RatingBadge from '@/components/RatingBadge.vue'
import { plural } from '@/utils/format'

defineProps({
  pkg: { type: Object, required: true },
})
</script>

<template>
  <RouterLink :to="`/packages/${pkg.package_id}`" class="package-card">
    <div class="media">
      <CoverImage :src="pkg.image_url" :text="pkg.city" height="190px" />
      <span class="chip dark city"><el-icon><Location /></el-icon>{{ pkg.city }}, {{ pkg.country }}</span>
      <span class="chip dark days">{{ plural(pkg.duration_days, 'day') }}</span>
    </div>
    <div class="body">
      <h3 class="title clamp-2">{{ pkg.title }}</h3>
      <div class="meta">
        <RatingBadge :rating="pkg.avg_rating" :count="pkg.review_count" />
      </div>
      <div v-if="pkg.people_sold" class="sold muted">
        <el-icon><User /></el-icon>{{ plural(pkg.people_sold, 'traveler') }} booked
      </div>
      <div class="foot">
        <PriceTag :value="pkg.base_price" prefix="from" unit="/ person" />
        <span class="go"><el-icon><ArrowRight /></el-icon></span>
      </div>
    </div>
  </RouterLink>
</template>

<style scoped>
.package-card {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
  color: inherit;
  background: var(--tg-surface);
  border: 1px solid var(--tg-border);
  border-radius: var(--tg-radius);
  box-shadow: var(--tg-shadow-sm);
  transition: transform 0.2s, box-shadow 0.2s;
}
.package-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--tg-shadow);
}
.package-card:hover :deep(.cover img) {
  transform: scale(1.06);
}
.media {
  position: relative;
}
.city {
  position: absolute;
  left: 12px;
  top: 12px;
}
.days {
  position: absolute;
  right: 12px;
  top: 12px;
}
.body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px 16px 16px;
}
.title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  line-height: 1.35;
}
.sold {
  display: flex;
  align-items: center;
  gap: 4px;
}
.foot {
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px dashed var(--tg-border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.go {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: var(--tg-primary-soft);
  color: var(--tg-primary);
  transition: background 0.2s, color 0.2s;
}
.package-card:hover .go {
  background: var(--tg-primary);
  color: #fff;
}
</style>
