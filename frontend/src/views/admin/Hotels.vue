<!--
  Hotels.vue —— 酒店管理（地址 /admin/hotels）
  表格列出全部酒店：名称、城市、星级、房型数、启用开关；可以按名称或城市搜索。
  启用开关直接调后端停用或启用（停用后前台搜不到、不能订，已有订单不受影响）。
  Add hotel 弹窗新建酒店，建好后直接进入编辑页添加房型；Edit 进入编辑页（/admin/hotels/:id）。
  酒店不能删除，只能停用（有订单的产品只停用、不删）。
-->
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { adminHotels, createHotel, setHotelStatus, adminDestinations } from '@/api/admin'
import { toggleActive } from '@/utils/admin'

const router = useRouter()
const rows = ref([])
const destinations = ref([])
const loading = ref(false)
const keyword = ref('')

// 按关键字在浏览器里筛选（酒店不多，不用请求后端）
const visible = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  return k ? rows.value.filter((h) => `${h.name} ${h.city}`.toLowerCase().includes(k)) : rows.value
})

async function load() {
  loading.value = true
  try {
    rows.value = await adminHotels()
  } finally {
    loading.value = false
  }
}
onMounted(async () => {
  load()
  destinations.value = await adminDestinations().catch(() => [])
})

// ---------- 新增酒店弹窗 ----------
const dialog = ref(false)
const saving = ref(false)
const formRef = ref()
const form = reactive({ destination_id: null, name: '', address: '', star_rating: 3, description: '', image_url: '' })
const rules = {
  destination_id: [{ required: true, message: 'Required', trigger: 'change' }],
  name: [{ required: true, message: 'Required', trigger: 'blur' }],
  address: [{ required: true, message: 'Required', trigger: 'blur' }],
}

function openCreate() {
  Object.assign(form, { destination_id: null, name: '', address: '', star_rating: 3, description: '', image_url: '' })
  dialog.value = true
  formRef.value?.clearValidate()
}

async function save() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    const hotel = await createHotel({ ...form, description: form.description || null, image_url: form.image_url || null })
    ElMessage.success('Hotel created. Now add its room types.')
    dialog.value = false
    router.push(`/admin/hotels/${hotel.hotel_id}`) // 去编辑页添加房型
  } catch {
    // http.js 已提示
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-card shadow="never">
    <div class="toolbar">
      <el-input v-model="keyword" :prefix-icon="Search" placeholder="Search by name or city" clearable style="width: 280px" />
      <el-button type="primary" :icon="Plus" @click="openCreate">Add hotel</el-button>
    </div>

    <el-table v-loading="loading" :data="visible">
      <el-table-column prop="hotel_id" label="ID" width="70" />
      <el-table-column prop="name" label="Name" min-width="220" />
      <el-table-column prop="city" label="City" width="140" />
      <el-table-column label="Stars" width="150">
        <template #default="{ row }"><el-rate :model-value="row.star_rating" disabled size="small" /></template>
      </el-table-column>
      <el-table-column prop="room_type_count" label="Room types" width="110" align="center" />
      <el-table-column label="Active" width="90" align="center">
        <template #default="{ row }">
          <el-switch v-model="row.is_active" @change="toggleActive(row, setHotelStatus, row.hotel_id)" />
        </template>
      </el-table-column>
      <el-table-column label="Actions" width="100" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="router.push(`/admin/hotels/${row.hotel_id}`)">Edit</el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-dialog v-model="dialog" title="Add hotel" width="600px">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
      <el-form-item label="City" prop="destination_id">
        <el-select v-model="form.destination_id" filterable placeholder="Choose a city" style="width: 100%">
          <el-option v-for="d in destinations" :key="d.destination_id" :label="`${d.city}, ${d.country}`" :value="d.destination_id" />
        </el-select>
      </el-form-item>
      <el-form-item label="Name" prop="name"><el-input v-model="form.name" /></el-form-item>
      <el-form-item label="Address" prop="address"><el-input v-model="form.address" /></el-form-item>
      <el-form-item label="Stars"><el-rate v-model="form.star_rating" /></el-form-item>
      <el-form-item label="Description"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>
      <el-form-item label="Image"><ImageUpload v-model="form.image_url" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialog = false">Cancel</el-button>
      <el-button type="primary" :loading="saving" @click="save">Create</el-button>
    </template>
  </el-dialog>
</template>
