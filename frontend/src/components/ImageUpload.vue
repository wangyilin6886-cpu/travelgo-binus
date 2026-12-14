<script setup>
import { computed } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { UPLOAD_URL } from '@/api/admin'

const model = defineModel({ type: String, default: '' })

const auth = useAuthStore()
const headers = computed(() => ({ Authorization: `Bearer ${auth.token}` }))

const TYPES = ['image/jpeg', 'image/png', 'image/webp']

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

function onSuccess(response) {
  model.value = response.url
  ElMessage.success('Image uploaded')
}

function onError(error) {
  let message = 'Upload failed'
  try {
    message = JSON.parse(error.message).detail || message
  } catch {
  }
  ElMessage.error(message)
}
</script>

<template>
  <div class="image-upload">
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
      <el-button v-if="model" link type="danger" @click="model = ''">Remove image</el-button>
    </div>
  </div>
</template>

<style scoped>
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
