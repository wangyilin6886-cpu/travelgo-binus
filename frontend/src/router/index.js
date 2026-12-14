
import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import CustomerLayout from '@/layouts/CustomerLayout.vue'
import AdminLayout from '@/layouts/AdminLayout.vue'

const customer = (file) => () => import(`@/views/customer/${file}.vue`)
const admin = (file) => () => import(`@/views/admin/${file}.vue`)

const login = { requiresAuth: true }

const routes = [
  { path: '/login', component: customer('Login'), meta: { title: 'Log in', guestOnly: true } },
  { path: '/register', component: customer('Register'), meta: { title: 'Sign up', guestOnly: true } },

  {
    path: '/',
    component: CustomerLayout,
    children: [
      { path: '', component: customer('Home'), meta: { title: 'Home' } },
      { path: 'flights', component: customer('FlightSearch'), meta: { title: 'Flights' } },
      { path: 'hotels', component: customer('HotelSearch'), meta: { title: 'Hotels' } },
      { path: 'hotels/:id', component: customer('HotelDetail'), meta: { title: 'Hotel' } },
      { path: 'packages', component: customer('PackageList'), meta: { title: 'Tour packages' } },
      { path: 'packages/:id', component: customer('PackageDetail'), meta: { title: 'Tour package' } },
      { path: 'checkout', component: customer('Checkout'), meta: { ...login, title: 'Checkout' } },
      { path: 'my-bookings', component: customer('MyBookings'), meta: { ...login, title: 'My bookings' } },
      { path: 'my-bookings/:id', component: customer('BookingDetail'), meta: { ...login, title: 'Booking' } },
      {
        path: 'my-bookings/:id/review/:packageId',
        component: customer('WriteReview'),
        meta: { ...login, title: 'Write a review' },
      },
      { path: 'profile', component: customer('Profile'), meta: { ...login, title: 'My profile' } },
    ],
  },

  {
    path: '/admin',
    component: AdminLayout,
    meta: { requiresAuth: true, role: 'admin' },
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

  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: (to, from, savedPosition) => savedPosition || { top: 0 },
})

router.beforeEach((to) => {
  const auth = useAuthStore()

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (to.meta.role === 'admin' && !auth.isAdmin) {
    return '/'
  }
  if (to.meta.guestOnly && auth.isLoggedIn) {
    return auth.isAdmin ? '/admin' : '/'
  }
})

router.afterEach((to) => {
  document.title = to.meta.title ? `${to.meta.title} · TravelGo` : 'TravelGo'
})

export default router
