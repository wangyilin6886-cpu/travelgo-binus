<!--
  FlightSearchForm.vue —— 机票搜索框：出发地、到达地、日期、人数
  用法：<FlightSearchForm :initial="route.query" />
  首页的「Flights」标签页和机票结果页的「Modify search」都用它。
  样子学携程：一排格子，每格上面是小字标签、中间是大号粗体的值、下面一行小字提示
  （城市所在的国家和机场代码、「Tomorrow」之类），最右边是渐变的大搜索按钮。
  格子的样式是几个搜索框共用的，写在 main.css 第 4 部分。
  点击 Search 后，把搜索条件放进地址参数，跳到 /flights?origin_id=1&dest_id=2&date=...&passengers=2。
  条件放在地址里的好处：结果页刷新不丢，也可以直接把地址发给别人。
-->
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
  // 初始值，通常是当前地址的参数（结果页用它把上次的条件填回表单）；地址参数都是字符串
  initial: { type: Object, default: () => ({}) },
})

const router = useRouter()
// 目的地下拉框的选项
const destinations = ref([])

// reactive：一个响应式对象，表单输入框改它、它变了页面也跟着变
const form = reactive({ origin_id: null, dest_id: null, date: '', passengers: 1 })

// 把 initial 填进表单：地址参数是字符串，编号和人数要转成数字，下拉框才能对上选项
function fill(q) {
  form.origin_id = q.origin_id ? Number(q.origin_id) : null
  form.dest_id = q.dest_id ? Number(q.dest_id) : null
  form.date = q.date || ''
  form.passengers = q.passengers ? Number(q.passengers) : 1
}

// 地址参数变了（例如在结果页又搜了一次、或浏览器后退），表单也跟着更新；immediate 表示一开始就执行一次
watch(() => props.initial, fill, { immediate: true })

// 组件显示出来以后加载目的地列表；失败时 http.js 已经弹出提示，这里给个空列表
onMounted(async () => {
  destinations.value = await getDestinations().catch(() => [])
})

// 格子下面的小字：选了城市就显示「国家 · 机场代码」，例如 Japan · NRT；没选就提示去选
function cityHint(id) {
  const d = destinations.value.find((x) => x.destination_id === id)
  return d ? `${d.country} · ${d.airport_code}` : 'Choose a city'
}

// 交换出发地和目的地
function swap() {
  ;[form.origin_id, form.dest_id] = [form.dest_id, form.origin_id]
}

// 点击 Search：检查条件，再跳到结果页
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
  <!-- @submit.prevent：按回车或点搜索按钮时提交，并阻止浏览器刷新页面 -->
  <form class="tg-search" @submit.prevent="submit">
    <!-- 出发地 + 到达地是一组，中间压着交换按钮 -->
    <div class="tg-search__route">
      <div class="field">
        <span class="field-label"><el-icon><PlaneIcon class="takeoff" /></el-icon>From</span>
        <!-- filterable：下拉框里可以打字搜索城市 -->
        <el-select v-model="form.origin_id" placeholder="Leaving from" filterable>
          <!-- label 只写城市名：选中后格子里显示大号的城市名；下拉列表里每项另外排成「城市 国家 代码」 -->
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
      <!-- value-format：选中的日期以 '2026-11-05' 这种字符串存进 form.date；
           format：格子里显示成 Thu, 05 Nov；disabled-date：过去的日子不能选 -->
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
      <!-- 1 到 9 人，和后端的限制一致 -->
      <NumberStepper v-model="form.passengers" :min="1" :max="9" class="stepper-line" />
      <span class="field-hint">Up to 9 per booking</span>
    </div>

    <button type="submit" class="go-btn">
      <el-icon><Search /></el-icon>Search
    </button>
  </form>
</template>

<style scoped>
/* 「From」前面的小飞机斜着向上，像起飞 */
.takeoff {
  transform: rotate(45deg);
}
/* 和旁边格子里的下拉框一样高，三个格子的提示文字才能对齐 */
.stepper-line {
  height: 30px;
}
/* 下拉列表里的每一项：左边城市（后面跟灰色的国家），右边加粗的机场代码 */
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
