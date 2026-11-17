<!--
  HotelSearchForm.vue —— 酒店搜索框：城市、入住和退房日期、房间数、客人数
  用法：<HotelSearchForm :initial="route.query" />
  首页的「Hotels」标签页和酒店结果页的「Modify search」都用它。
  和机票搜索框一样是一排「格子」（样式在 main.css 第 4 部分）：
    城市 | 入住 → 退房（标签旁边显示一共几晚）| 房间和客人 | 搜索按钮
  「房间和客人」学携程：格子里只显示「1 room · 2 guests」，点一下弹出小面板，在里面加减。
  点击 Search 后跳到 /hotels?destination_id=2&check_in=...&check_out=...&rooms=1&guests=2。
  客人数（guests）是开发文档里没有、前端补上的：购物车要知道一共几个人，酒店也要住得下这么多人。
-->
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

// 地址参数 → 表单；入住和退房日期合在一个「日期范围」选择器里，所以是一个两项的数组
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

// 选中的日期一共几晚，显示在日期格子的标签旁边
const nightCount = computed(() => (form.dates?.length === 2 ? nights(form.dates[0], form.dates[1]) : 0))

// 城市格子下面的小字：所在国家
const countryHint = computed(
  () => destinations.value.find((d) => d.destination_id === form.destination_id)?.country || 'Choose a city',
)

function submit() {
  if (!form.destination_id || form.dates?.length !== 2) {
    ElMessage.warning('Please choose a city and your check-in and check-out dates')
    return
  }
  // 开发文档的规则：退房要晚于入住，最多住 30 晚；不符合时不发请求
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
      <!-- type="daterange"：选一个日期范围，结果是 [入住, 退房] 两个字符串 -->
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
      <!-- el-popover：点 reference（这里是那行文字）时，在它下面弹出一个小面板 -->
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
/* 标签旁边「3 nights」的小胶囊，比标签文字再小一点 */
.nights {
  padding: 0 8px;
  font-size: 11px;
}
.opt-country {
  color: var(--tg-text-light);
  margin-left: 4px;
}
/* 弹出面板里的一行：左边名称和说明，右边加减按钮 */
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
