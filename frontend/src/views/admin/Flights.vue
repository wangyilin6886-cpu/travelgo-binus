<!--
  Flights.vue —— 航班管理（地址 /admin/flights）
  评分要求的「数据录入」界面之一。两个标签页：
    1. Flights：按航班号、航空公司、日期筛选；表格列出航班号、航线（CGK → NRT）、起降时间、票价、
       已售 / 总座位、启用开关；弹窗新增和修改航班；没有订单的航班可以删除，有订单的会被拒绝（409），
       提示改用停用。修改总座位时，数据库触发器会让剩余座位跟着加减。
    2. Airlines：航空公司的增删改。
  前端也先检查：出发地和目的地不同、到达晚于起飞、票价和座位大于 0（数据库 CHECK 约束也会拦）。
  从 Dashboard 的低库存点过来时，地址里带着 flight_no 和 date，筛选会自动填好。
-->
<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import {
  adminFlights,
  createFlight,
  updateFlight,
  setFlightStatus,
  deleteFlight,
  adminAirlines,
  createAirline,
  updateAirline,
  deleteAirline,
  adminDestinations,
} from '@/api/admin'
import { toggleActive, confirmDelete } from '@/utils/admin'
import { money, formatTime } from '@/utils/format'

const route = useRoute()
const tab = ref('flights')

// 下拉框选项
const airlines = ref([])
const destinations = ref([])

// ---------- 航班列表 ----------
const flights = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const loading = ref(false)
// 筛选条件，初始值取地址参数（从 Dashboard 点过来时有）
const filters = reactive({
  flight_no: route.query.flight_no || '',
  airline_id: null,
  date: route.query.date || '',
})

async function loadFlights() {
  loading.value = true
  try {
    const data = await adminFlights({
      flight_no: filters.flight_no || undefined,
      airline_id: filters.airline_id || undefined,
      date: filters.date || undefined,
      page: page.value,
      size,
    })
    flights.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}

function search() {
  page.value = 1
  loadFlights()
}

async function loadAirlines() {
  airlines.value = await adminAirlines().catch(() => [])
}

onMounted(async () => {
  loadFlights()
  loadAirlines()
  destinations.value = await adminDestinations().catch(() => [])
})

// ---------- 航班弹窗 ----------
const flightDialog = ref(false)
const flightEditingId = ref(null)
const flightFormRef = ref()
const savingFlight = ref(false)
const emptyFlight = () => ({
  airline_id: null,
  flight_no: '',
  origin_id: null,
  dest_id: null,
  depart_time: '',
  arrive_time: '',
  price: 1000000,
  total_seats: 30,
})
const flightForm = reactive(emptyFlight())

const flightRules = {
  airline_id: [{ required: true, message: 'Required', trigger: 'change' }],
  flight_no: [
    { required: true, message: 'Required', trigger: 'blur' },
    { pattern: /^[A-Z0-9]{2}\d{1,4}$/, message: 'e.g. GA874', trigger: 'blur' },
  ],
  origin_id: [{ required: true, message: 'Required', trigger: 'change' }],
  // 目的地：必填，而且不能和出发地相同
  dest_id: [
    { required: true, message: 'Required', trigger: 'change' },
    {
      validator: (r, v, cb) => (v && v === flightForm.origin_id ? cb(new Error('Must differ from origin')) : cb()),
      trigger: 'change',
    },
  ],
  depart_time: [{ required: true, message: 'Required', trigger: 'change' }],
  // 到达时间：必填，而且要晚于起飞时间（时间字符串格式一样，可以直接比较大小）
  arrive_time: [
    { required: true, message: 'Required', trigger: 'change' },
    {
      validator: (r, v, cb) =>
        v && flightForm.depart_time && v <= flightForm.depart_time ? cb(new Error('Must be after departure')) : cb(),
      trigger: 'change',
    },
  ],
}

function openFlight(row) {
  flightEditingId.value = row?.flight_id ?? null
  Object.assign(
    flightForm,
    emptyFlight(),
    row
      ? {
          airline_id: row.airline_id,
          flight_no: row.flight_no,
          origin_id: row.origin_id,
          dest_id: row.dest_id,
          depart_time: row.depart_time,
          arrive_time: row.arrive_time,
          price: Number(row.price),
          total_seats: row.total_seats,
        }
      : {},
  )
  flightDialog.value = true
  flightFormRef.value?.clearValidate()
}

async function saveFlight() {
  try {
    await flightFormRef.value.validate()
  } catch {
    return
  }
  savingFlight.value = true
  try {
    if (flightEditingId.value) await updateFlight(flightEditingId.value, { ...flightForm })
    else await createFlight({ ...flightForm })
    ElMessage.success('Flight saved')
    flightDialog.value = false
    loadFlights()
  } catch {
    // 航班号 + 起飞时间重复（409）、总座位少于已售（400）等，http.js 已提示
  } finally {
    savingFlight.value = false
  }
}

async function removeFlight(row) {
  if (!(await confirmDelete(`flight ${row.flight_no}`))) return
  try {
    await deleteFlight(row.flight_id)
    ElMessage.success('Flight deleted')
    loadFlights()
  } catch {
    // 有订单时返回 409，http.js 会显示后端的提示（建议改用停用）
  }
}

// ---------- 航空公司弹窗 ----------
const airlineDialog = ref(false)
const airlineEditingId = ref(null)
const airlineFormRef = ref()
const airlineForm = reactive({ name: '', code: '' })
const savingAirline = ref(false)
const airlineRules = {
  name: [{ required: true, message: 'Required', trigger: 'blur' }],
  code: [
    { required: true, message: 'Required', trigger: 'blur' },
    { pattern: /^[A-Z0-9]{2}$/, message: '2 characters, e.g. GA', trigger: 'blur' },
  ],
}

function openAirline(row) {
  airlineEditingId.value = row?.airline_id ?? null
  Object.assign(airlineForm, row ? { name: row.name, code: row.code } : { name: '', code: '' })
  airlineDialog.value = true
  airlineFormRef.value?.clearValidate()
}

async function saveAirline() {
  try {
    await airlineFormRef.value.validate()
  } catch {
    return
  }
  savingAirline.value = true
  try {
    if (airlineEditingId.value) await updateAirline(airlineEditingId.value, { ...airlineForm })
    else await createAirline({ ...airlineForm })
    ElMessage.success('Airline saved')
    airlineDialog.value = false
    loadAirlines()
  } catch {
    // http.js 已提示
  } finally {
    savingAirline.value = false
  }
}

async function removeAirline(row) {
  if (!(await confirmDelete(row.name))) return
  try {
    await deleteAirline(row.airline_id)
    ElMessage.success('Airline deleted')
    loadAirlines()
  } catch {
    // 还有航班时返回 409
  }
}
</script>

<template>
  <el-card shadow="never">
    <el-tabs v-model="tab">
      <!-- ========== 航班 ========== -->
      <el-tab-pane label="Flights" name="flights">
        <div class="toolbar">
          <el-form inline @submit.prevent="search" class="filters">
            <el-form-item>
              <el-input v-model="filters.flight_no" placeholder="Flight no." clearable style="width: 140px" />
            </el-form-item>
            <el-form-item>
              <el-select v-model="filters.airline_id" placeholder="Airline" clearable style="width: 180px">
                <el-option v-for="a in airlines" :key="a.airline_id" :label="`${a.code} · ${a.name}`" :value="a.airline_id" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-date-picker v-model="filters.date" type="date" value-format="YYYY-MM-DD" placeholder="Departure date" style="width: 160px" />
            </el-form-item>
            <el-form-item>
              <el-button :icon="Search" native-type="submit">Search</el-button>
            </el-form-item>
          </el-form>
          <el-button type="primary" :icon="Plus" @click="openFlight()">Add flight</el-button>
        </div>

        <el-table v-loading="loading" :data="flights">
          <el-table-column label="Flight" width="120">
            <template #default="{ row }"><strong>{{ row.flight_no }}</strong></template>
          </el-table-column>
          <el-table-column label="Route" width="130">
            <template #default="{ row }">{{ row.origin }} → {{ row.destination }}</template>
          </el-table-column>
          <el-table-column label="Departure" min-width="150">
            <template #default="{ row }">{{ formatTime(row.depart_time) }}</template>
          </el-table-column>
          <el-table-column label="Arrival" min-width="150">
            <template #default="{ row }">{{ formatTime(row.arrive_time) }}</template>
          </el-table-column>
          <el-table-column label="Price" width="140" align="right">
            <template #default="{ row }">{{ money(row.price) }}</template>
          </el-table-column>
          <el-table-column label="Sold / seats" width="120" align="center">
            <template #default="{ row }">
              <span :class="{ 'danger-text': row.available_seats < 5 }">{{ row.seats_sold }} / {{ row.total_seats }}</span>
            </template>
          </el-table-column>
          <el-table-column label="Active" width="90" align="center">
            <template #default="{ row }">
              <el-switch v-model="row.is_active" @change="toggleActive(row, setFlightStatus, row.flight_id)" />
            </template>
          </el-table-column>
          <el-table-column label="Actions" width="140" fixed="right">
            <template #default="{ row }">
              <el-button link type="primary" @click="openFlight(row)">Edit</el-button>
              <el-button link type="danger" @click="removeFlight(row)">Delete</el-button>
            </template>
          </el-table-column>
        </el-table>

        <div class="pager">
          <el-pagination
            v-model:current-page="page"
            :page-size="size"
            :total="total"
            layout="prev, pager, next, total"
            hide-on-single-page
            @current-change="loadFlights"
          />
        </div>
      </el-tab-pane>

      <!-- ========== 航空公司 ========== -->
      <el-tab-pane label="Airlines" name="airlines">
        <div class="toolbar">
          <strong>{{ airlines.length }} airlines</strong>
          <el-button type="primary" :icon="Plus" @click="openAirline()">Add airline</el-button>
        </div>
        <el-table :data="airlines">
          <el-table-column prop="code" label="Code" width="100" />
          <el-table-column prop="name" label="Name" min-width="220" />
          <el-table-column prop="flight_count" label="Flights" width="100" align="center" />
          <el-table-column label="Actions" width="150">
            <template #default="{ row }">
              <el-button link type="primary" @click="openAirline(row)">Edit</el-button>
              <el-button link type="danger" @click="removeAirline(row)">Delete</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </el-card>

  <!-- 航班弹窗 -->
  <el-dialog v-model="flightDialog" :title="flightEditingId ? 'Edit flight' : 'Add flight'" width="620px">
    <el-form ref="flightFormRef" :model="flightForm" :rules="flightRules" label-width="120px">
      <el-form-item label="Airline" prop="airline_id">
        <el-select v-model="flightForm.airline_id" style="width: 100%">
          <el-option v-for="a in airlines" :key="a.airline_id" :label="`${a.code} · ${a.name}`" :value="a.airline_id" />
        </el-select>
      </el-form-item>
      <el-form-item label="Flight no." prop="flight_no">
        <el-input v-model="flightForm.flight_no" style="width: 160px" @input="(v) => (flightForm.flight_no = v.toUpperCase())" />
      </el-form-item>
      <el-form-item label="From" prop="origin_id">
        <el-select v-model="flightForm.origin_id" filterable style="width: 100%">
          <el-option v-for="d in destinations" :key="d.destination_id" :label="`${d.city} (${d.airport_code})`" :value="d.destination_id" />
        </el-select>
      </el-form-item>
      <el-form-item label="To" prop="dest_id">
        <el-select v-model="flightForm.dest_id" filterable style="width: 100%">
          <el-option v-for="d in destinations" :key="d.destination_id" :label="`${d.city} (${d.airport_code})`" :value="d.destination_id" />
        </el-select>
      </el-form-item>
      <!-- type="datetime"：选日期和时间；value-format 和后端的时间格式一致 -->
      <el-form-item label="Departure (WIB)" prop="depart_time">
        <el-date-picker v-model="flightForm.depart_time" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" format="DD MMM YYYY HH:mm" />
      </el-form-item>
      <el-form-item label="Arrival (WIB)" prop="arrive_time">
        <el-date-picker v-model="flightForm.arrive_time" type="datetime" value-format="YYYY-MM-DDTHH:mm:ss" format="DD MMM YYYY HH:mm" />
      </el-form-item>
      <el-form-item label="Price / person">
        <el-input-number v-model="flightForm.price" :min="1" :step="50000" style="width: 200px" />
      </el-form-item>
      <el-form-item label="Total seats">
        <el-input-number v-model="flightForm.total_seats" :min="1" :max="900" />
        <span v-if="flightEditingId" class="muted hint">Remaining seats are adjusted automatically</span>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="flightDialog = false">Cancel</el-button>
      <el-button type="primary" :loading="savingFlight" @click="saveFlight">Save</el-button>
    </template>
  </el-dialog>

  <!-- 航空公司弹窗 -->
  <el-dialog v-model="airlineDialog" :title="airlineEditingId ? 'Edit airline' : 'Add airline'" width="460px">
    <el-form ref="airlineFormRef" :model="airlineForm" :rules="airlineRules" label-width="90px">
      <el-form-item label="Name" prop="name"><el-input v-model="airlineForm.name" /></el-form-item>
      <el-form-item label="Code" prop="code">
        <el-input v-model="airlineForm.code" maxlength="2" style="width: 100px" @input="(v) => (airlineForm.code = v.toUpperCase())" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="airlineDialog = false">Cancel</el-button>
      <el-button type="primary" :loading="savingAirline" @click="saveAirline">Save</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.filters .el-form-item {
  margin-bottom: 0;
}
.hint {
  margin-left: 10px;
}
</style>
