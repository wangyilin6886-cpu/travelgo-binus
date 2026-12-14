<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Calendar, Location, Search, User } from '@element-plus/icons-vue'
import NumberStepper from '@/components/NumberStepper.vue'
import { getDestinations } from '@/api/catalog'
import { fromToday, isPastDate, nights, plural } from '@/utils/format'

const props = defineProps({
  initial: { type: Object, default: () => ({}) },
})

const router = useRouter()
const destinations = ref([])
const form = reactive({ destination_id: null, dates: [], rooms: 1, guests: 2 })

function fill(q) {
  form.destination_id = q.destination_id ? Number(q.destination_id) : null
  form.dates = q.check_in && q.check_out ? [q.check_in, q.check_out] : []
  form.rooms = q.rooms ? Number(q.rooms) : 1
  form.guests = q.guests ? Number(q.guests) : 2
}
watch(() => props.initial, fill, { immediate: true })

onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
})

const nightCount = computed(() => (form.dates?.length === 2 ? nights(form.dates[0], form.dates[1]) : 0))

const countryHint = computed(
  () => destinations.value.find((d) => d.destination_id === form.destination_id)?.country || 'Choose a city',
)

function submit() {
  if (!form.destination_id || form.dates?.length !== 2) {
    ElMessage.warning('Please choose a city and your check-in and check-out dates')
    return
  }
  if (nightCount.value < 1 || nightCount.value > 30) {
    ElMessage.warning('A hotel stay must be 1 to 30 nights')
    return
  }
  const [checkIn, checkOut] = form.dates
  router.push({
    path: '/hotels',
    query: {
      destination_id: form.destination_id,
      check_in: checkIn,
      check_out: checkOut,
      rooms: form.rooms,
      guests: form.guests,
    },
  })
}
</script>

<template>
  <form class="tg-search tg-search--hotel" @submit.prevent="submit">
    <div class="field">
      <span class="field-label"><el-icon><Location /></el-icon>City</span>
      <el-select v-model="form.destination_id" placeholder="Where to?" filterable>
        <el-option v-for="d in destinations" :key="d.destination_id" :label="d.city" :value="d.destination_id">
          <span>{{ d.city }} <small class="opt-country">{{ d.country }}</small></span>
        </el-option>
      </el-select>
      <span class="field-hint">{{ countryHint }}</span>
    </div>

    <div class="field">
      <span class="field-label">
        <el-icon><Calendar /></el-icon>Check-in → Check-out
        <span v-if="nightCount" class="chip blue nights">{{ plural(nightCount, 'night') }}</span>
      </span>
      <el-date-picker
        v-model="form.dates"
        type="daterange"
        range-separator="→"
        start-placeholder="Check-in"
        end-placeholder="Check-out"
        value-format="YYYY-MM-DD"
        format="ddd, DD MMM"
        :disabled-date="isPastDate"
        :clearable="false"
      />
      <span class="field-hint">{{ form.dates?.length === 2 ? `Check-in ${fromToday(form.dates[0]).toLowerCase()}` : 'Pick your dates' }}</span>
    </div>

    <div class="field">
      <span class="field-label"><el-icon><User /></el-icon>Rooms &amp; guests</span>
      <el-popover trigger="click" placement="bottom" :width="270">
        <template #reference>
          <span class="field-value">{{ plural(form.rooms, 'room') }} · {{ plural(form.guests, 'guest') }}</span>
        </template>
        <div class="pop-row">
          <div>
            <strong>Rooms</strong>
            <div class="muted">Up to 10</div>
          </div>
          <NumberStepper v-model="form.rooms" :min="1" :max="10" />
        </div>
        <div class="pop-row">
          <div>
            <strong>Guests</strong>
            <div class="muted">Everyone in your trip</div>
          </div>
          <NumberStepper v-model="form.guests" :min="1" :max="9" />
        </div>
      </el-popover>
      <span class="field-hint">Click to change</span>
    </div>

    <button type="submit" class="go-btn">
      <el-icon><Search /></el-icon>Search
    </button>
  </form>
</template>

<style scoped>
.nights {
  padding: 0 8px;
  font-size: 11px;
}
.opt-country {
  color: var(--tg-text-light);
  margin-left: 4px;
}
.pop-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 2px;
}
.pop-row + .pop-row {
  border-top: 1px solid var(--tg-border);
}
</style>
