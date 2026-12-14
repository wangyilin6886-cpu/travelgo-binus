<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import ImageUpload from '@/components/ImageUpload.vue'
import { adminDestinations, createDestination, updateDestination, deleteDestination } from '@/api/admin'
import { confirmDelete } from '@/utils/admin'

const rows = ref([])
const loading = ref(false)

const dialog = ref(false)
const editingId = ref(null)
const saving = ref(false)
const formRef = ref()
const empty = () => ({ city: '', country: '', airport_code: '', description: '', image_url: '' })
const form = reactive(empty())

const rules = {
  city: [{ required: true, message: 'Required', trigger: 'blur' }],
  country: [{ required: true, message: 'Required', trigger: 'blur' }],
  airport_code: [
    { required: true, message: 'Required', trigger: 'blur' },
    { pattern: /^[A-Z]{3}$/, message: '3 capital letters, e.g. CGK', trigger: 'blur' },
  ],
}

async function load() {
  loading.value = true
  try {
    rows.value = await adminDestinations()
  } finally {
    loading.value = false
  }
}
onMounted(load)

function open(row) {
  editingId.value = row?.destination_id ?? null
  Object.assign(form, empty(), row ? { ...row, description: row.description || '', image_url: row.image_url || '' } : {})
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
  const body = {
    city: form.city.trim(),
    country: form.country.trim(),
    airport_code: form.airport_code,
    description: form.description || null,
    image_url: form.image_url || null,
  }
  try {
    if (editingId.value) await updateDestination(editingId.value, body)
    else await createDestination(body)
    ElMessage.success('Saved')
    dialog.value = false
    load()
  } catch {
  } finally {
    saving.value = false
  }
}

async function remove(row) {
  if (!(await confirmDelete(row.city))) return
  try {
    await deleteDestination(row.destination_id)
    ElMessage.success('Deleted')
    load()
  } catch {
  }
}
</script>

<template>
  <el-card shadow="never">
    <div class="toolbar">
      <strong>{{ rows.length }} destinations</strong>
      <el-button type="primary" :icon="Plus" @click="open()">Add destination</el-button>
    </div>

    <el-table v-loading="loading" :data="rows">
      <el-table-column prop="destination_id" label="ID" width="70" />
      <el-table-column prop="city" label="City" min-width="140" />
      <el-table-column prop="country" label="Country" min-width="140" />
      <el-table-column prop="airport_code" label="Airport" width="100" />
      <el-table-column prop="description" label="Description" min-width="260" show-overflow-tooltip />
      <el-table-column label="Actions" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="open(row)">Edit</el-button>
          <el-button link type="danger" @click="remove(row)">Delete</el-button>
        </template>
      </el-table-column>
    </el-table>
  </el-card>

  <el-dialog v-model="dialog" :title="editingId ? 'Edit destination' : 'Add destination'" width="560px">
    <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
      <el-form-item label="City" prop="city"><el-input v-model="form.city" /></el-form-item>
      <el-form-item label="Country" prop="country"><el-input v-model="form.country" /></el-form-item>
      <el-form-item label="Airport code" prop="airport_code">
        <el-input v-model="form.airport_code" maxlength="3" style="width: 120px" @input="(v) => (form.airport_code = v.toUpperCase())" />
      </el-form-item>
      <el-form-item label="Description">
        <el-input v-model="form.description" type="textarea" :rows="3" />
      </el-form-item>
      <el-form-item label="Image"><ImageUpload v-model="form.image_url" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="dialog = false">Cancel</el-button>
      <el-button type="primary" :loading="saving" @click="save">Save</el-button>
    </template>
  </el-dialog>
</template>
