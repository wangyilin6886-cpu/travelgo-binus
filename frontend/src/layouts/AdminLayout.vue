<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  DataLine,
  Location,
  OfficeBuilding,
  Promotion,
  Suitcase,
  Tickets,
  User,
  ChatLineSquare,
  Histogram,
} from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const MENU = [
  { path: '/admin', label: 'Dashboard', icon: DataLine },
  { path: '/admin/destinations', label: 'Destinations', icon: Location },
  { path: '/admin/hotels', label: 'Hotels', icon: OfficeBuilding },
  { path: '/admin/flights', label: 'Flights', icon: Promotion },
  { path: '/admin/packages', label: 'Tour packages', icon: Suitcase },
  { path: '/admin/bookings', label: 'Bookings', icon: Tickets },
  { path: '/admin/users', label: 'Users', icon: User },
  { path: '/admin/reviews', label: 'Reviews', icon: ChatLineSquare },
  { path: '/admin/reports', label: 'Reports', icon: Histogram },
]

const activeMenu = computed(() => {
  const match = [...MENU]
    .sort((a, b) => b.path.length - a.path.length)
    .find((m) => route.path === m.path || route.path.startsWith(m.path + '/'))
  return match?.path || '/admin'
})

function logout() {
  auth.logout()
  router.push('/login')
}
</script>

<template>
  <el-container class="admin">
    <el-aside width="220px" class="aside no-print">
      <div class="logo">TravelGo <span>Admin</span></div>
      <el-menu :default-active="activeMenu" router background-color="#1f2d3d" text-color="#bfcbd9" active-text-color="#409eff">
        <el-menu-item v-for="m in MENU" :key="m.path" :index="m.path">
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header no-print">
        <strong>{{ route.meta.title }}</strong>
        <div class="right">
          <span class="muted">{{ auth.user?.full_name }}</span>
          <el-button link @click="router.push('/')">Back to site</el-button>
          <el-button link type="danger" @click="logout">Log out</el-button>
        </div>
      </el-header>
      <el-main class="main">
        <RouterView />
      </el-main>
    </el-container>
  </el-container>
</template>

<style scoped>
.admin {
  min-height: 100vh;
}
.aside {
  background: #1f2d3d;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  padding-left: 20px;
  color: #fff;
  font-size: 18px;
  font-weight: 700;
}
.logo span {
  margin-left: 6px;
  font-size: 12px;
  font-weight: 400;
  color: #bfcbd9;
}
.aside :deep(.el-menu) {
  border-right: none;
}
.header {
  background: #fff;
  border-bottom: 1px solid var(--tg-border);
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.right {
  display: flex;
  align-items: center;
  gap: 16px;
}
.main {
  background: var(--tg-bg);
}
</style>
