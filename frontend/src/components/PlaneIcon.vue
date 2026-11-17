<!--
  PlaneIcon.vue —— 飞机图标
  Element Plus 的图标库里没有飞机，这里用一段 SVG 自己画一个
  （图形取自 Google Material Icons 的 "flight"，Apache 2.0 许可，可以免费使用）。
  用法和 Element Plus 的图标完全一样，放进 <el-icon> 里：
    <el-icon><PlaneIcon /></el-icon>
  图形默认机头朝上；要朝右（航线图上那样）就在外面加 CSS：transform: rotate(90deg)。
  fill="currentColor"：填充色跟随文字颜色，所以给 el-icon 设 color 就能改飞机的颜色。
-->
<template>
  <!-- viewBox="0 0 24 24"：画布是 24×24，实际大小由 el-icon 决定（默认和文字一样大） -->
  <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor" aria-hidden="true">
    <path
      d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5l8 2.5z"
    />
  </svg>
</template>
