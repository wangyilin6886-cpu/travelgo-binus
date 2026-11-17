<!--
  StatusTag.vue —— 订单状态标签（胶囊形，前面一个小圆点）
  用法：<StatusTag :status="booking.status" />
  按开发文档第 9 节的约定上色：pending 橙、confirmed 绿、completed 灰、cancelled 红。
  我的订单、订单详情、后台订单列表都用它，颜色全站一致。
-->
<script setup>
import { computed } from 'vue'

// props：父组件传进来的数据。status 是后端返回的订单状态
const props = defineProps({
  status: { type: String, required: true },
})

// 每种状态对应的 el-tag 颜色类型和显示文字
const STYLES = {
  pending: { type: 'warning', label: 'Pending payment' },
  confirmed: { type: 'success', label: 'Confirmed' },
  completed: { type: 'info', label: 'Completed' },
  cancelled: { type: 'danger', label: 'Cancelled' },
}

// computed：根据 props 算出来的值，status 变了会自动重新算。未知状态原样显示
const style = computed(() => STYLES[props.status] || { type: 'info', label: props.status })
</script>

<template>
  <!-- effect="light"：浅色底；round：两头圆的胶囊形 -->
  <el-tag :type="style.type" effect="light" round class="status-tag">
    <span class="dot" />{{ style.label }}
  </el-tag>
</template>

<style scoped>
.status-tag {
  font-weight: 600;
}
/* 文字前面的小圆点，颜色跟着文字颜色（currentColor） */
.dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  margin-right: 6px;
  border-radius: 50%;
  background: currentColor;
  vertical-align: middle;
}
</style>
