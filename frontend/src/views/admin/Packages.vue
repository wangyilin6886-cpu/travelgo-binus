<!--
  Packages.vue —— 套餐管理（地址 /admin/packages）
  评分要求的「数据录入」界面之一。
  表格列出全部套餐：名称、目的地、天数、每人价格、出发日期期数、启用开关；可以按名称或城市搜索。
  Add package 弹窗新建套餐（目的地、名称、天数、价格、简介、行程、图片），建好后进入编辑页添加出发日期；
  Edit 进入编辑页（/admin/packages/:id）。套餐不能删除，只能停用。
-->
<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { adminPackages, createPackage, setPackageStatus, adminDestinations } from '@/api/admin'
import { toggleActive } from '@/utils/admin'
import { money } from '@/utils/format'

const router = useRouter()
const rows = ref([])
const destinations = ref([])
const loading = ref(false)
const keyword = ref('')

const visible = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  return k ? rows.value.filter((p) => `${p.title} ${p.city}`.toLowerCase().includes(k)) : rows.value
})

async function load() {
  loading.value = true
  try {
    rows.value = await adminPackages()
  } finally {
    loading.value = false
  }
}
onMounted(async () => {
  load()
  destinations.value = await adminDestinations().catch(() => [])
})

// ---------- 新增套餐弹窗 ----------
const dialog = ref(false)
const saving = ref(false)
const formRef = ref()
const empty = () => ({
  destination_id: null,
  title: '',
  duration_days: 3,
  base_price: 3000000,
  description: '',
  itinerary: '',
  image_url: '',
})
const form = reactive(empty())
const rules = {
  destination_id: [{ required: true, message: 'Required', trigger: 'change' }],
  title: [{ required: true, message: 'Required', trigger: 'blur' }],
}

function openCreate() {
  Object.assign(form, empty())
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
    const pkg = await createPackage({
      ...form,
      description: form.description || null,
      itinerary: form.itinerary || null,
      image_url: form.image_url || null,
    })
    ElMessage.success('Package created. Now add its departure dates.')
    dialog.value = false
    router.push(`/admin/packages/${pkg.package_id}`)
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
      <el-input v-model="keyword" :prefix-icon="Search" placeholder="Search by title or city" clearable style="width: 280px" />
      <el-button type="primary" :icon="Plus" @click="openCreate">Add package</el-button>
    </div>

    <el-table v-loading="loading" :data="visible">
      <el-table-column prop="package_id" label="ID" width="70" />
      <el-table-column prop="title" label="Title" min-width="220" />
      <el-table-column prop="city" label="Destination" width="140" />
      <el-table-column prop="duration_days" label="Days" width="80" align="center" />
      <el-table-column label="Price / person" width="150" align="right">
        <template #default="{ row }">{{ money(row.base_price) }}</template>
      </el-table-column>
      <el-table-column prop="schedule_count" label="Departures" width="110" align="center" />
      <el-table-column label="Active" width="90" align="center">
        <template #default="{ row }">
          <el-switch v-model="row.is_active" @change="toggleActive(row, setPackageStatus, row.package_id)" />
        </template>
      </el-table-column>
      <el-table-column label="Actions" width="100" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="router.push(`/admin/packages/${row.package_id}`)">Edit</el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-dialog v-model="dialog" title="Add package" width="640px">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="120px">
      <el-form-item label="Destination" prop="destination_id">
        <el-select v-model="form.destination_id" filterable style="width: 100%">
          <el-option v-for="d in destinations" :key="d.destination_id" :label="`${d.city}, ${d.country}`" :value="d.destination_id" />
        </el-select>
      </el-form-item>
      <el-form-item label="Title" prop="title"><el-input v-model="form.title" /></el-form-item>
      <el-form-item label="Days"><el-input-number v-model="form.duration_days" :min="1" :max="30" /></el-form-item>
      <el-form-item label="Price / person">
        <el-input-number v-model="form.base_price" :min="1" :step="100000" style="width: 200px" />
      </el-form-item>
      <el-form-item label="Description"><el-input v-model="form.description" type="textarea" :rows="2" /></el-form-item>
      <el-form-item label="Itinerary">
        <el-input v-model="form.itinerary" type="textarea" :rows="5" placeholder="One line per day, e.g. Day 1: Arrive and check in" />
      </el-form-item>
      <el-form-item label="Image"><ImageUpload v-model="form.image_url" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialog = false">Cancel</el-button>
      <el-button type="primary" :loading="saving" @click="save">Create</el-button>
    </template>
  </el-dialog>
</template>
