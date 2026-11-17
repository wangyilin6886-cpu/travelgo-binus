// =====================================================================
// router/index.js —— 路由：浏览器地址对应显示哪个页面
//
// 页面分三组：
//   1. 登录、注册：单独显示，没有导航栏；
//   2. 前台页面：套在 CustomerLayout 里（顶部导航栏 + 页脚），地址是 /、/flights、/my-bookings 等；
//   3. 后台页面：套在 AdminLayout 里（左侧菜单），地址都以 /admin 开头。
// 「套在里面」靠的是嵌套路由：父路由的组件是布局，布局里放一个 <RouterView />，子路由的页面显示在那里。
//
// 权限写在每个路由的 meta 里：
//   requiresAuth: true  需要登录；没登录时跳到登录页，登录后回到原来的页面
//   role: 'admin'       只有管理员能进；客户进来会被送回首页
// 子路由会继承父路由的 meta，所以 /admin 下面的页面只要在 /admin 上写一次。
// 路由守卫只是让界面更友好，真正的权限检查在后端：没有权限的请求后端会返回 401 或 403。
// =====================================================================

import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import CustomerLayout from '@/layouts/CustomerLayout.vue'
import AdminLayout from '@/layouts/AdminLayout.vue'

// 页面组件用「懒加载」：() => import(...) 表示访问到这个页面时才去下载它的代码，
// 首次打开网站不用一次下载全部页面，速度更快。
const customer = (file) => () => import(`@/views/customer/${file}.vue`)
const admin = (file) => () => import(`@/views/admin/${file}.vue`)

// 需要登录的前台页面共用的 meta
const login = { requiresAuth: true }

const routes = [
  // ---------- 登录、注册（不套布局） ----------
  { path: '/login', component: customer('Login'), meta: { title: 'Log in', guestOnly: true } },
  { path: '/register', component: customer('Register'), meta: { title: 'Sign up', guestOnly: true } },

  // ---------- 前台页面（套在 CustomerLayout 里） ----------
  {
    path: '/',
    component: CustomerLayout,
    children: [
      { path: '', component: customer('Home'), meta: { title: 'Home' } },
      { path: 'flights', component: customer('FlightSearch'), meta: { title: 'Flights' } },
      { path: 'hotels', component: customer('HotelSearch'), meta: { title: 'Hotels' } },
      { path: 'hotels/:id', component: customer('HotelDetail'), meta: { title: 'Hotel' } },     // :id 是酒店编号
      { path: 'packages', component: customer('PackageList'), meta: { title: 'Tour packages' } },
      { path: 'packages/:id', component: customer('PackageDetail'), meta: { title: 'Tour package' } },
      { path: 'checkout', component: customer('Checkout'), meta: { ...login, title: 'Checkout' } },
      { path: 'my-bookings', component: customer('MyBookings'), meta: { ...login, title: 'My bookings' } },
      { path: 'my-bookings/:id', component: customer('BookingDetail'), meta: { ...login, title: 'Booking' } },
      // 写评价：:id 是订单编号，:packageId 是要评价的套餐编号
      {
        path: 'my-bookings/:id/review/:packageId',
        component: customer('WriteReview'),
        meta: { ...login, title: 'Write a review' },
      },
      { path: 'profile', component: customer('Profile'), meta: { ...login, title: 'My profile' } },
    ],
  },

  // ---------- 后台页面（套在 AdminLayout 里，全部要求管理员） ----------
  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, role: 'admin' }, // 子路由都继承这一条
    children: [
      { path: '', component: admin('Dashboard'), meta: { title: 'Dashboard' } },
      { path: 'destinations', component: admin('Destinations'), meta: { title: 'Destinations' } },
      { path: 'hotels', component: admin('Hotels'), meta: { title: 'Hotels' } },
      { path: 'hotels/:id', component: admin('HotelEdit'), meta: { title: 'Edit hotel' } },
      { path: 'flights', component: admin('Flights'), meta: { title: 'Flights' } },
      { path: 'packages', component: admin('Packages'), meta: { title: 'Tour packages' } },
      { path: 'packages/:id', component: admin('PackageEdit'), meta: { title: 'Edit package' } },
      { path: 'bookings', component: admin('Bookings'), meta: { title: 'Bookings' } },
      { path: 'bookings/:id', component: admin('BookingDetail'), meta: { title: 'Booking' } },
      { path: 'users', component: admin('Users'), meta: { title: 'Users' } },
      { path: 'users/:id', component: admin('UserDetail'), meta: { title: 'User' } },
      { path: 'reviews', component: admin('Reviews'), meta: { title: 'Reviews' } },
      { path: 'reports', component: admin('Reports'), meta: { title: 'Reports' } },
    ],
  },

  // 其他所有地址（写错的、不存在的）都送回首页
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  // createWebHistory：地址是普通的 /flights 形式（不带 #）
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  // 切换页面时回到顶部；浏览器前进后退时回到原来的滚动位置
  scrollBehavior: (to, from, savedPosition) => savedPosition || { top: 0 },
})

// 路由守卫：每次跳转页面之前执行，返回一个地址表示改去那里，什么都不返回表示放行
router.beforeEach((to) => {
  const auth = useAuthStore()

  // 需要登录但没登录：去登录页，并把原地址放在 redirect 参数里，登录成功后回来
  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  // 只有管理员能进的页面，客户访问时送回首页
  if (to.meta.role === 'admin' && !auth.isAdmin) {
    return '/'
  }
  // 已经登录的人再打开登录页、注册页，直接送去首页或后台
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return auth.isAdmin ? '/admin' : '/'
  }
})

// 跳转完成后，把浏览器标签页的标题改成「页面名 · TravelGo」
router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · TravelGo` : 'TravelGo'
})

export default router
