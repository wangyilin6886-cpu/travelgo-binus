<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import ImageUpload from '@/components/ImageUpload.vue'
import {
  adminPackage,
  updatePackage,
  adminDestinations,
  createSchedule,
  updateSchedule,
  deleteSchedule,
} from '@/api/admin'
import { confirmDelete } from '@/utils/admin'
import { formatDate, addDays, today } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const packageId = route.params.id

const loading = ref(true)
const destinations = ref([])
const schedules = ref([])

const formRef = ref()
const form = reactive({
  destination_id: null,
  title: '',
  duration_days: 1,
  base_price: 1,
  description: '',
  itinerary: '',
  image_url: '',
})
const saving = ref(false)
const rules = {
  destination_id: [{ required: true, message: 'Required', trigger: 'change' }],
  title: [{ required: true, message: 'Required', trigger: 'blur' }],
}

async function load() {
  loading.value = true
  try {
    const p = await adminPackage(packageId)
    Object.assign(form, {
      destination_id: p.destination_id,
      title: p.title,
      duration_days: p.duration_days,
      base_price: Number(p.base_price),
      description: p.description || '',
      itinerary: p.itinerary || '',
      image_url: p.image_url || '',
    })
    schedules.value = p.schedules
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  load()
  destinations.value = await adminDestinations().catch(() => [])
})

async function savePackage() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  saving.value = true
  try {
    await updatePackage(packageId, {
      ...form,
      description: form.description || null,
      itinerary: form.itinerary || null,
      image_url: form.image_url || null,
    })
    ElMessage.success('Package saved')
  } catch {
  } finally {
    saving.value = false
  }
}

const scheduleDialog = ref(false)
const scheduleEditingId = ref(null)
const scheduleForm = reactive({ start_date: '', end_date: '', total_slots: 15 })
const savingSchedule = ref(false)

function openSchedule(row) {
  scheduleEditingId.value = row?.schedule_id ?? null
  if (row) {
    Object.assign(scheduleForm, { start_date: row.start_date, end_date: row.end_date, total_slots: row.total_slots })
  } else {
    const start = addDays(today(), 30)
    Object.assign(scheduleForm, { start_date: start, end_date: addDays(start, form.duration_days - 1), total_slots: 15 })
  }
  scheduleDialog.value = true
}

function onStartChange(start) {
  if (start) scheduleForm.end_date = addDays(start, form.duration_days - 1)
}

async function saveSchedule() {
  if (!scheduleForm.start_date || !scheduleForm.end_date) {
    ElMessage.warning('Please choose the dates')
    return
  }
  if (scheduleForm.end_date < scheduleForm.start_date) {
    ElMessage.warning('End date cannot be before start date')
    return
  }
  savingSchedule.value = true
  try {
    if (scheduleEditingId.value) await updateSchedule(scheduleEditingId.value, { ...scheduleForm })
    else await createSchedule(packageId, { ...scheduleForm })
    ElMessage.success('Departure saved')
    scheduleDialog.value = false
    load()
  } catch {
  } finally {
    savingSchedule.value = false
  }
}

async function removeSchedule(row) {
  if (!(await confirmDelete(`the departure on ${formatDate(row.start_date)}`))) return
  try {
    await deleteSchedule(row.schedule_id)
    ElMessage.success('Departure deleted')
    load()
  } catch {
  }
}
</script>

<template>
  <div v-loading="loading">
    <div class="toolbar">
      <el-button link @click="router.push('/admin/packages')">‹ Back to packages</el-button>
    </div>

    <el-card shadow="never" class="section">
      <template #header><strong>Package details</strong></template>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="120px" style="max-width: 760px">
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
          <el-input v-model="form.itinerary" type="textarea" :rows="6" placeholder="One line per day" />
        </el-form-item>
        <el-form-item label="Image"><ImageUpload v-model="form.image_url" /></el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="saving" @click="savePackage">Save package</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="toolbar no-margin">
          <strong>Departure dates</strong>
          <el-button type="primary" :icon="Plus" size="small" @click="openSchedule()">Add departure</el-button>
        </div>
      </template>
      <el-table :data="schedules" empty-text="No departures yet">
        <el-table-column label="Start" width="150">
          <template #default="{ row }">{{ formatDate(row.start_date) }}</template>
        </el-table-column>
        <el-table-column label="End" width="150">
          <template #default="{ row }">{{ formatDate(row.end_date) }}</template>
        </el-table-column>
        <el-table-column prop="total_slots" label="Total slots" width="110" align="center" />
        <el-table-column label="Sold" width="90" align="center">
          <template #default="{ row }">{{ row.total_slots - row.available_slots }}</template>
        </el-table-column>
        <el-table-column label="Left" width="90" align="center">
          <template #default="{ row }">
            <span :class="{ 'danger-text': row.available_slots < 3 }">{{ row.available_slots }}</span>
          </template>
        </el-table-column>
        <el-table-column label="Actions" min-width="150">
          <template #default="{ row }">
            <el-button link type="primary" @click="openSchedule(row)">Edit</el-button>
            <el-button link type="danger" @click="removeSchedule(row)">Delete</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="scheduleDialog" :title="scheduleEditingId ? 'Edit departure' : 'Add departure'" width="460px">
      <el-form label-width="110px">
        <el-form-item label="Start date">
          <el-date-picker
            v-model="scheduleForm.start_date"
            type="date"
            value-format="YYYY-MM-DD"
            format="DD MMM YYYY"
            @change="onStartChange"
          />
        </el-form-item>
        <el-form-item label="End date">
          <el-date-picker v-model="scheduleForm.end_date" type="date" value-format="YYYY-MM-DD" format="DD MMM YYYY" />
        </el-form-item>
        <el-form-item label="Total slots">
          <el-input-number v-model="scheduleForm.total_slots" :min="1" :max="500" />
        </el-form-item>
        <p class="muted">Remaining slots are calculated automatically from bookings.</p>
      </el-form>
      <template #footer>
        <el-button @click="scheduleDialog = false">Cancel</el-button>
        <el-button type="primary" :loading="savingSchedule" @click="saveSchedule">Save</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.no-margin {
  margin-bottom: 0;
}
</style>
