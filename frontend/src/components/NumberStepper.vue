<!--
  NumberStepper.vue —— 加减数字的小控件：「(−) 2 (+)」
  用法：<NumberStepper v-model="form.passengers" :min="1" :max="9" />
  搜索框里的人数、间数，酒店详情的房间数，套餐详情的人数都用它。
  比 Element Plus 的 el-input-number 更小巧，放进搜索框的「格子」里不显得笨重。
  到了最小值，减号按钮自动变灰不能点；到了最大值，加号同理。
-->
<script setup>
import { Minus, Plus } from '@element-plus/icons-vue'

// defineModel()：让这个组件支持 v-model。父组件写 v-model="x"，这里的 value 就是 x；
// 给 value.value 赋值，父组件的 x 会跟着变（Vue 3.4 以后的写法，省掉 props + emit 两步）
const value = defineModel({ type: Number, default: 1 })

defineProps({
  min: { type: Number, default: 1 },
  max: { type: Number, default: 9 },
})
</script>

<template>
  <div class="stepper">
    <!-- type="button"：放在表单里时，点它不会触发表单提交（按钮默认 type 是 submit） -->
    <button type="button" :disabled="value <= min" aria-label="Decrease" @click="value--">
      <el-icon><Minus /></el-icon>
    </button>
    <span class="value">{{ value }}</span>
    <button type="button" :disabled="value >= max" aria-label="Increase" @click="value++">
      <el-icon><Plus /></el-icon>
    </button>
  </div>
</template>

<style scoped>
.stepper {
  display: inline-flex;
  align-items: center;
  gap: 10px;
}
/* 圆形小按钮：细边框，鼠标移上去变主色 */
.stepper button {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1px solid var(--tg-border);
  background: #fff;
  color: var(--tg-primary);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s;
}
.stepper button:hover:not(:disabled) {
  border-color: var(--tg-primary);
  background: var(--tg-primary-soft);
}
.stepper button:disabled {
  color: #c0c6d0;
  cursor: not-allowed;
}
.value {
  min-width: 18px;
  text-align: center;
  font-size: 16px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}
</style>
