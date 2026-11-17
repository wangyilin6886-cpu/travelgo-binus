<!--
  AdminLayout.vue —— 后台布局：所有后台页面外面的「框」
  左边是菜单（Dashboard、目的地、酒店、航班、套餐、订单、用户、评价、报表），
  右边上方是标题栏（当前页面名、管理员名字、回前台、退出），
  右边下方的 <RouterView /> 显示当前后台页面。
  路由里后台页面都是 /admin 的子路由，所以都显示在这个布局里面（见 router/index.js）。
-->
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

// 菜单项：地址、显示文字、图标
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

// 当前该高亮哪个菜单项：/admin/hotels/3 这种详情页也高亮「Hotels」。
// 从最长的地址开始找，第一个能匹配当前地址开头的就是它（/admin 放最后，避免什么都匹配到它）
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
  <!-- el-container：Element Plus 的布局容器；el-aside 是侧边栏，el-header 是顶栏，el-main 是主内容 -->
  <el-container class="admin">
    <el-aside width="220px" class="aside no-print">
      <div class="logo">TravelGo <span>Admin</span></div>
      <!-- el-menu：菜单。router 属性表示点击菜单项时跳到它的 index（这里就是地址）；default-active 是高亮项 -->
      <el-menu :default-active="activeMenu" router background-color="#1f2d3d" text-color="#bfcbd9" active-text-color="#409eff">
        <el-menu-item v-for="m in MENU" :key="m.path" :index="m.path">
          <!-- component :is：按变量动态显示组件，这里是每个菜单项各自的图标 -->
          <el-icon><component :is="m.icon" /></el-icon>
          <span>{{ m.label }}</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header no-print">
        <!-- 当前页面的名字，取自路由 meta.title -->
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
/* 去掉菜单右边默认的白色边线 */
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
