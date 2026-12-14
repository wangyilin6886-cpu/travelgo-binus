<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: { type: String, required: true },
})

const STYLES = {
  pending: { type: 'warning', label: 'Pending payment' },
  confirmed: { type: 'success', label: 'Confirmed' },
  completed: { type: 'info', label: 'Completed' },
  cancelled: { type: 'danger', label: 'Cancelled' },
}

const style = computed(() => STYLES[props.status] || { type: 'info', label: props.status })
</script>

<template>
  <el-tag :type="style.type" effect="light" round class="status-tag">
    <span class="dot" />{{ style.label }}
  </el-tag>
</template>

<style scoped>
.status-tag {
  font-weight: 600;
}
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
