<!--
  HotelEdit.vue —— 编辑酒店和它的房型（地址 /admin/hotels/:id）
  上面是酒店信息表单（城市、名称、地址、星级、介绍、图片），点 Save 保存；
  下面是房型子表（名称、每间住几人、每晚价格、总间数），在弹窗里新增或修改，也可以删除。
  被订过的房型不能删除（外键 RESTRICT，后端返回 409）。
  剩余房间不在这里改：它是按订单实时算的，只要改总间数。
-->
<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import ImageUpload from '@/components/ImageUpload.vue'
import {
  adminHotel,
  updateHotel,
  adminDestinations,
  createRoomType,
  updateRoomType,
  deleteRoomType,
} from '@/api/admin'
import { confirmDelete } from '@/utils/admin'
import { money } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const hotelId = route.params.id

const loading = ref(true)
const destinations = ref([])
const roomTypes = ref([])

// ---------- 酒店表单 ----------
const formRef = ref()
const form = reactive({ destination_id: null, name: '', address: '', star_rating: 3, description: '', image_url: '' })
const saving = ref(false)
const rules = {
  destination_id: [{ required: true, message: 'Required', trigger: 'change' }],
  name: [{ required: true, message: 'Required', trigger: 'blur' }],
  address: [{ required: true, message: 'Required', trigger: 'blur' }],
}

// 加载酒店详情：表单字段和房型列表
async function load() {
  loading.value = true
  try {
    const h = await adminHotel(hotelId)
    Object.assign(form, {
      destination_id: h.destination_id,
      name: h.name,
      address: h.address,
      star_rating: h.star_rating,
      description: h.description || '',
      image_url: h.image_url || '',
    })
    roomTypes.value = h.room_types
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  load()
  destinations.value = await adminDestinations().catch(() => [])
})

async function saveHotel() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    await updateHotel(hotelId, { ...form, description: form.description || null, image_url: form.image_url || null })
    ElMessage.success('Hotel saved')
  } catch {
    // http.js 已提示
  } finally {
    saving.value = false
  }
}

// ---------- 房型弹窗 ----------
const roomDialog = ref(false)
const roomEditingId = ref(null)
const roomFormRef = ref()
const roomForm = reactive({ name: '', capacity: 2, price_per_night: 1000000, total_rooms: 5 })
const savingRoom = ref(false)
const roomRules = { name: [{ required: true, message: 'Required', trigger: 'blur' }] }

function openRoom(row) {
  roomEditingId.value = row?.room_type_id ?? null
  Object.assign(
    roomForm,
    row
      ? { name: row.name, capacity: row.capacity, price_per_night: Number(row.price_per_night), total_rooms: row.total_rooms }
      : { name: '', capacity: 2, price_per_night: 1000000, total_rooms: 5 },
  )
  roomDialog.value = true
  roomFormRef.value?.clearValidate()
}

async function saveRoom() {
  try {
    await roomFormRef.value.validate()
  } catch {
    return
  }
  savingRoom.value = true
  try {
    if (roomEditingId.value) await updateRoomType(roomEditingId.value, { ...roomForm })
    else await createRoomType(hotelId, { ...roomForm })
    ElMessage.success('Room type saved')
    roomDialog.value = false
    load()
  } catch {
    // http.js 已提示
  } finally {
    savingRoom.value = false
  }
}

async function removeRoom(row) {
  if (!(await confirmDelete(`room type "${row.name}"`))) return
  try {
    await deleteRoomType(row.room_type_id)
    ElMessage.success('Room type deleted')
    load()
  } catch {
    // 被订过时返回 409，http.js 已提示
  }
}
</script>

<template>
  <div v-loading="loading">
    <div class="toolbar">
      <el-button link @click="router.push('/admin/hotels')">‹ Back to hotels</el-button>
    </div>

    <el-card shadow="never" class="section">
      <template #header><strong>Hotel details</strong></template>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px" style="max-width: 700px">
        <el-form-item label="City" prop="destination_id">
          <el-select v-model="form.destination_id" filterable style="width: 100%">
            <el-option v-for="d in destinations" :key="d.destination_id" :label="`${d.city}, ${d.country}`" :value="d.destination_id" />
          </el-select>
        </el-form-item>
        <el-form-item label="Name" prop="name"><el-input v-model="form.name" /></el-form-item>
        <el-form-item label="Address" prop="address"><el-input v-model="form.address" /></el-form-item>
        <el-form-item label="Stars"><el-rate v-model="form.star_rating" /></el-form-item>
        <el-form-item label="Description"><el-input v-model="form.description" type="textarea" :rows="3" /></el-form-item>
        <el-form-item label="Image"><ImageUpload v-model="form.image_url" /></el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="saveHotel">Save hotel</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="toolbar no-margin">
          <strong>Room types</strong>
          <el-button type="primary" :icon="Plus" size="small" @click="openRoom()">Add room type</el-button>
        </div>
      </template>
      <el-table :data="roomTypes" empty-text="No room types yet">
        <el-table-column prop="name" label="Name" min-width="160" />
        <el-table-column prop="capacity" label="Sleeps" width="100" align="center" />
        <el-table-column label="Price / night" width="160" align="right">
          <template #default="{ row }">{{ money(row.price_per_night) }}</template>
        </el-table-column>
        <el-table-column prop="total_rooms" label="Total rooms" width="120" align="center" />
        <el-table-column label="Actions" width="150">
          <template #default="{ row }">
            <el-button link type="primary" @click="openRoom(row)">Edit</el-button>
            <el-button link type="danger" @click="removeRoom(row)">Delete</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="roomDialog" :title="roomEditingId ? 'Edit room type' : 'Add room type'" width="480px">
      <el-form ref="roomFormRef" :model="roomForm" :rules="roomRules" label-width="130px">
        <el-form-item label="Name" prop="name"><el-input v-model="roomForm.name" placeholder="Standard, Deluxe..." /></el-form-item>
        <el-form-item label="Sleeps"><el-input-number v-model="roomForm.capacity" :min="1" :max="10" /></el-form-item>
        <el-form-item label="Price / night">
          <el-input-number v-model="roomForm.price_per_night" :min="1" :step="50000" style="width: 200px" />
        </el-form-item>
        <el-form-item label="Total rooms"><el-input-number v-model="roomForm.total_rooms" :min="1" :max="500" /></el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="roomDialog = false">Cancel</el-button>
        <el-button type="primary" :loading="savingRoom" @click="saveRoom">Save</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.no-margin {
  margin-bottom: 0;
}
</style>
