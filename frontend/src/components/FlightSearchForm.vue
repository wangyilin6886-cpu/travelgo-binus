<script setup>
import { onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Calendar, Location, Search, Switch, User } from '@element-plus/icons-vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import NumberStepper from '@/components/NumberStepper.vue'
import { getDestinations } from '@/api/catalog'
import { fromToday, isPastDate } from '@/utils/format'

const props = defineProps({
  initial: { type: Object, default: () => ({}) },
})

const router = useRouter()
const destinations = ref([])

const form = reactive({ origin_id: null, dest_id: null, date: '', passengers: 1 })

function fill(q) {
  form.origin_id = q.origin_id ? Number(q.origin_id) : null
  form.dest_id = q.dest_id ? Number(q.dest_id) : null
  form.date = q.date || ''
  form.passengers = q.passengers ? Number(q.passengers) : 1
}

watch(() => props.initial, fill, { immediate: true })

onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
})

function cityHint(id) {
  const d = destinations.value.find((x) => x.destination_id === id)
  return d ? `${d.country} · ${d.airport_code}` : 'Choose a city'
}

function swap() {
  ;[form.origin_id, form.dest_id] = [form.dest_id, form.origin_id]
}

function submit() {
  if (!form.origin_id || !form.dest_id || !form.date) {
    ElMessage.warning('Please choose where you fly from, where to, and the date')
    return
  }
  if (form.origin_id === form.dest_id) {
    ElMessage.warning('Origin and destination must be different')
    return
  }
  router.push({ path: '/flights', query: { ...form } })
}
</script>

<template>
  <form class="tg-search" @submit.prevent="submit">
    <div class="tg-search__route">
      <div class="field">
        <span class="field-label"><el-icon><PlaneIcon class="takeoff" /></el-icon>From</span>
        <el-select v-model="form.origin_id" placeholder="Leaving from" filterable>
          <el-option v-for="d in destinations" :key="d.destination_id" :label="d.city" :value="d.destination_id">
            <div class="opt">
              <span>{{ d.city }} <small>{{ d.country }}</small></span>
              <b>{{ d.airport_code }}</b>
            </div>
          </el-option>
        </el-select>
        <span class="field-hint">{{ cityHint(form.origin_id) }}</span>
      </div>

      <button type="button" class="swap-btn" title="Swap" aria-label="Swap origin and destination" @click="swap">
        <el-icon><Switch /></el-icon>
      </button>

      <div class="field">
        <span class="field-label"><el-icon><Location /></el-icon>To</span>
        <el-select v-model="form.dest_id" placeholder="Going to" filterable>
          <el-option v-for="d in destinations" :key="d.destination_id" :label="d.city" :value="d.destination_id">
            <div class="opt">
              <span>{{ d.city }} <small>{{ d.country }}</small></span>
              <b>{{ d.airport_code }}</b>
            </div>
          </el-option>
        </el-select>
        <span class="field-hint">{{ cityHint(form.dest_id) }}</span>
      </div>
    </div>

    <div class="field">
      <span class="field-label"><el-icon><Calendar /></el-icon>Departure</span>
      <el-date-picker
        v-model="form.date"
        type="date"
        placeholder="Pick a date"
        value-format="YYYY-MM-DD"
        format="ddd, DD MMM"
        :disabled-date="isPastDate"
        :clearable="false"
      />
      <span class="field-hint">{{ fromToday(form.date) || 'One way' }}</span>
    </div>

    <div class="field">
      <span class="field-label"><el-icon><User /></el-icon>Travelers</span>
      <NumberStepper v-model="form.passengers" :min="1" :max="9" class="stepper-line" />
      <span class="field-hint">Up to 9 per booking</span>
    </div>

    <button type="submit" class="go-btn">
      <el-icon><Search /></el-icon>Search
    </button>
  </form>
</template>

<style scoped>
.takeoff {
  transform: rotate(45deg);
}
.stepper-line {
  height: 30px;
}
.opt {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
}
.opt small {
  color: var(--tg-text-light);
  margin-left: 4px;
}
.opt b {
  color: var(--tg-text-secondary);
  font-size: 12px;
}
</style>
