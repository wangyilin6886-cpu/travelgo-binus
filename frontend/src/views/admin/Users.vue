<!--
  Users.vue —— 用户管理（地址 /admin/users）
  按姓名或邮箱搜索；表格列出姓名、邮箱、电话、角色、订单数、注册日期、启用开关，分页；
  停用后这个账号不能登录。不能停用自己：自己那一行的开关是灰的（后端也会拦）。
  点姓名进入用户详情和订单历史（/admin/users/:id）。
-->
<script setup>
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Search } from '@element-plus/icons-vue'
import { adminUsers, setUserStatus } from '@/api/admin'
import { useAuthStore } from '@/stores/auth'
import { toggleActive } from '@/utils/admin'
import { formatDate } from '@/utils/format'

const router = useRouter()
const auth = useAuthStore()

const rows = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const q = ref('')
const loading = ref(false)

async function load() {
  loading.value = true
  try {
    const data = await adminUsers({ q: q.value.trim() || undefined, page: page.value, size })
    rows.value = data.items
    total.value = data.total
  } finally {
    loading.value = false
  }
}
onMounted(load)

function search() {
  page.value = 1
  load()
}
</script>

<template>
  <el-card shadow="never">
    <div class="toolbar">
      <el-form inline @submit.prevent="search">
        <el-form-item class="no-margin">
          <el-input v-model="q" :prefix-icon="Search" placeholder="Name or email" clearable style="width: 260px" />
        </el-form-item>
        <el-form-item class="no-margin">
          <el-button native-type="submit">Search</el-button>
        </el-form-item>
      </el-form>
      <span class="muted">{{ total }} users</span>
    </div>

    <el-table v-loading="loading" :data="rows">
      <el-table-column label="Name" min-width="170">
        <template #default="{ row }">
          <el-button link type="primary" @click="router.push(`/admin/users/${row.user_id}`)">{{ row.full_name }}</el-button>
        </template>
      </el-table-column>
      <el-table-column prop="email" label="Email" min-width="200" />
      <el-table-column prop="phone" label="Phone" width="140" />
      <el-table-column label="Role" width="110">
        <template #default="{ row }">
          <el-tag :type="row.role === 'admin' ? 'danger' : 'info'" size="small">{{ row.role }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="booking_count" label="Bookings" width="100" align="center" />
      <el-table-column label="Registered" width="130">
        <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="Active" width="90" align="center">
        <template #default="{ row }">
          <!-- 自己那一行禁用开关 -->
          <el-switch
            v-model="row.is_active"
            :disabled="row.user_id === auth.user?.user_id"
            @change="toggleActive(row, setUserStatus, row.user_id)"
          />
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
        @current-change="load"
      />
    </div>
  </el-card>
</template>

<style scoped>
.no-margin {
  margin-bottom: 0;
}
</style>
