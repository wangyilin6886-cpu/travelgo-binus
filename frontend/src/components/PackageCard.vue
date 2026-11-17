<!--
  PackageCard.vue —— 套餐卡片
  用法：<PackageCard :pkg="item" />
  首页的推荐套餐和套餐列表页都用它。整张卡片是一个链接，点击进入套餐详情。
  上半部分是封面图，图上压着两个半透明黑底标签：左上角城市、右上角天数
  （不用毛玻璃白：图片上半部分常常是天空，白字压在浅色上看不清）；
  下半部分：名称（最多两行）、评分徽章、售出人数、每人价格。
  鼠标移上去：卡片上浮一点、阴影变深、图片慢慢放大。
-->
<script setup>
import { ArrowRight, Location, User } from '@element-plus/icons-vue'
import CoverImage from '@/components/CoverImage.vue'
import PriceTag from '@/components/PriceTag.vue'
import RatingBadge from '@/components/RatingBadge.vue'
import { plural } from '@/utils/format'

defineProps({
  // 套餐卡片对象，字段见 api/catalog.js 的 getPackages
  pkg: { type: Object, required: true },
})
</script>

<template>
  <!-- RouterLink：站内跳转链接，点击时只换页面内容，不会整页刷新 -->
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
      <!-- 售出人数来自视图 v_package_stats；还没人买时不显示 -->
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
/* 悬停：上浮 4 像素 + 阴影加深；里面的图片放大到 106%（图片的过渡动画写在 CoverImage 里） */
.package-card:hover {
  transform: translateY(-4px);
  box-shadow: var(--tg-shadow);
}
.package-card:hover :deep(.cover img) {
  transform: scale(1.06);
}
/* 图片区：position: relative，里面的两个标签用 absolute 定位到角上 */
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
  flex: 1; /* 撑满卡片剩下的高度，这样同一行的卡片底部（价格那行）能对齐 */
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
/* 价格那一行放在最底部：margin-top: auto 把它推到卡片底边 */
.foot {
  margin-top: auto;
  padding-top: 8px;
  border-top: 1px dashed var(--tg-border);
  display: flex;
  justify-content: space-between;
  align-items: center;
}
/* 右下角的小圆箭头，悬停整张卡片时变成主色实心 */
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
