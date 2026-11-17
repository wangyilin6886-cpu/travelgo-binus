<!--
  ImageUpload.vue —— 后台的图片上传框（酒店、套餐、目的地的图片）
  用法：<ImageUpload v-model="form.image_url" />
  选中图片后直接上传到后端 /api/admin/uploads，后端返回图片地址，组件把地址写回 v-model 绑定的变量。
  上传前先在浏览器里检查：只能是 jpg / png / webp，不能超过 2 MB（和后端的限制一致）。
-->
<script setup>
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { UPLOAD_URL } from '@/api/admin'

// v-model 在组件内部就是一个名叫 modelValue 的 prop，加上一个 update:modelValue 事件
const model = defineModel({ type: String, default: '' })

const auth = useAuthStore()
// el-upload 是自己发请求的，不经过 http.js，所以令牌要在这里手动放进请求头
const headers = computed(() => ({ Authorization: `Bearer ${auth.token}` }))

// 允许的图片类型
const TYPES = ['image/jpeg', 'image/png', 'image/webp']

// 上传之前执行：返回 false 就不上传
function beforeUpload(file) {
  if (!TYPES.includes(file.type)) {
    ElMessage.error('Please choose a JPG, PNG or WebP image')
    return false
  }
  if (file.size > 2 * 1024 * 1024) {
    ElMessage.error('The image must be smaller than 2 MB')
    return false
  }
  return true
}

// 上传成功：后端返回 { url }，写回 v-model
function onSuccess(response) {
  model.value = response.url
  ElMessage.success('Image uploaded')
}

// 上传失败：取出后端的 detail 显示，没有就给一句通用提示
function onError(error) {
  let message = 'Upload failed'
  try {
    message = JSON.parse(error.message).detail || message
  } catch {
    // error.message 不是 JSON，就用通用提示
  }
  ElMessage.error(message)
}
</script>

<template>
  <div class="image-upload">
    <!--
      el-upload：Element Plus 的上传组件。
      action 是上传地址；name="file" 是后端接收文件的字段名；show-file-list 关掉文件列表，只显示预览图；
      accept 让文件选择框里只显示图片。
    -->
    <el-upload
      class="uploader"
      :action="UPLOAD_URL"
      name="file"
      :headers="headers"
      :show-file-list="false"
      accept=".jpg,.jpeg,.png,.webp"
      :before-upload="beforeUpload"
      :on-success="onSuccess"
      :on-error="onError"
    >
      <img v-if="model" :src="model" class="preview" alt="Uploaded image" />
      <el-icon v-else class="plus"><Plus /></el-icon>
    </el-upload>
    <div class="actions">
      <span class="muted">JPG / PNG / WebP, up to 2 MB</span>
      <!-- 已有图片时可以清除 -->
      <el-button v-if="model" link type="danger" @click="model = ''">Remove image</el-button>
    </div>
  </div>
</template>

<style scoped>
/* :deep() 让 scoped 样式能作用到 el-upload 组件内部生成的元素 */
.uploader :deep(.el-upload) {
  width: 200px;
  height: 120px;
  border: 1px dashed var(--el-border-color);
  border-radius: 6px;
  cursor: pointer;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
}
.uploader :deep(.el-upload:hover) {
  border-color: var(--el-color-primary);
}
.preview {
  width: 100%;
  height: 100%;
  object-fit: cover;
}
.plus {
  font-size: 28px;
  color: #8c939d;
}
.actions {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 4px;
}
</style>
