<script setup>
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowDown,
  CreditCard,
  Iphone,
  Money,
  OfficeBuilding,
  Setting,
  ShoppingCart,
  Suitcase,
  SwitchButton,
  Tickets,
  User,
} from '@element-plus/icons-vue'
import PlaneIcon from '@/components/PlaneIcon.vue'
import { useAuthStore } from '@/stores/auth'
import { useCartStore } from '@/stores/cart'
import { initials } from '@/utils/format'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()
const cart = useCartStore()

const NAV = [
  { to: '/flights', label: 'Flights', icon: PlaneIcon },
  { to: '/hotels', label: 'Hotels', icon: OfficeBuilding },
  { to: '/packages', label: 'Packages', icon: Suitcase },
]

const isActive = (to) => route.path === to || route.path.startsWith(`${to}/`)

const firstName = computed(() => (auth.user?.full_name || '').split(' ')[0])

const bump = ref(false)
watch(
  () => cart.count,
  (now, before) => {
    if (now > before) {
      bump.value = true
      setTimeout(() => (bump.value = false), 600)
    }
  },
)

function onCommand(command) {
  if (command === 'logout') {
    auth.logout()
    ElMessage.success('You have logged out')
    router.push('/')
  } else {
    router.push(command)
  }
}
</script>

<template>
  <div class="layout tg-customer">
    <header class="header no-print">
      <div class="inner">
        <RouterLink to="/" class="logo" aria-label="TravelGo home">
          <span class="logo-mark"><el-icon><PlaneIcon /></el-icon></span>
          <span class="logo-text">Travel<span>Go</span></span>
        </RouterLink>

        <nav class="nav">
          <RouterLink v-for="item in NAV" :key="item.to" :to="item.to" :class="{ active: isActive(item.to) }">
            <el-icon><component :is="item.icon" /></el-icon>
            <span class="label">{{ item.label }}</span>
          </RouterLink>
        </nav>

        <div class="right">
          <RouterLink to="/checkout" class="trip-btn" :class="{ bump }">
            <el-badge :value="cart.count" :hidden="cart.count === 0" type="danger">
              <el-icon :size="18"><ShoppingCart /></el-icon>
            </el-badge>
            <span class="label">My trip</span>
          </RouterLink>

          <el-dropdown v-if="auth.isLoggedIn" trigger="click" @command="onCommand">
            <button type="button" class="user">
              <span class="avatar">{{ initials(auth.user?.full_name) }}</span>
              <span class="label">{{ firstName }}</span>
              <el-icon><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="/my-bookings" :icon="Tickets">My bookings</el-dropdown-item>
                <el-dropdown-item command="/profile" :icon="User">My profile</el-dropdown-item>
                <el-dropdown-item v-if="auth.isAdmin" command="/admin" :icon="Setting">Admin panel</el-dropdown-item>
                <el-dropdown-item command="logout" divided :icon="SwitchButton">Log out</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>

          <template v-else>
            <RouterLink to="/login" class="login-link">Log in</RouterLink>
            <el-button type="primary" round class="signup" @click="router.push('/register')">Sign up</el-button>
          </template>
        </div>
      </div>
    </header>

    <main class="main">
      <RouterView />
    </main>

    <footer class="footer no-print">
      <div class="footer-inner">
        <div class="brand">
          <RouterLink to="/" class="logo light">
            <span class="logo-mark"><el-icon><PlaneIcon /></el-icon></span>
            <span class="logo-text">Travel<span>Go</span></span>
          </RouterLink>
          <p>Flights, hotels and tour packages in one trip. Book once, pay once.</p>
        </div>
        <div class="col">
          <h4>Explore</h4>
          <RouterLink to="/flights">Flights</RouterLink>
          <RouterLink to="/hotels">Hotels</RouterLink>
          <RouterLink to="/packages">Tour packages</RouterLink>
        </div>
        <div class="col">
          <h4>Your account</h4>
          <RouterLink to="/my-bookings">My bookings</RouterLink>
          <RouterLink to="/checkout">My trip</RouterLink>
          <RouterLink to="/profile">My profile</RouterLink>
        </div>
        <div class="col">
          <h4>We accept</h4>
          <span class="pay"><el-icon><CreditCard /></el-icon>Credit card</span>
          <span class="pay"><el-icon><Iphone /></el-icon>E-wallet</span>
          <span class="pay"><el-icon><Money /></el-icon>Bank transfer</span>
        </div>
      </div>
      <div class="footer-bottom">
        © 2026 TravelGo · Prices in Indonesian rupiah (IDR) · All times are Jakarta time (WIB)
      </div>
    </footer>
  </div>
</template>

<style scoped>
.layout {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

.header {
  position: sticky;
  top: 0;
  z-index: 20;
  background: rgba(255, 255, 255, 0.85);
  backdrop-filter: saturate(180%) blur(14px);
  -webkit-backdrop-filter: saturate(180%) blur(14px);
  border-bottom: 1px solid rgba(230, 235, 242, 0.8);
}
.inner {
  max-width: var(--tg-page-width);
  margin: 0 auto;
  height: var(--tg-header-height);
  padding: 0 16px;
  display: flex;
  align-items: center;
  gap: 28px;
}

.logo {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--tg-text);
}
.logo-mark {
  width: 36px;
  height: 36px;
  border-radius: 11px;
  background: var(--tg-gradient);
  color: #fff;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  box-shadow: 0 6px 14px rgba(10, 108, 255, 0.3);
}
.logo-mark .el-icon {
  transform: rotate(45deg);
}
.logo-text {
  font-size: 21px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.logo-text span {
  color: var(--tg-primary);
}

.nav {
  display: flex;
  gap: 4px;
  flex: 1;
}
.nav a {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border-radius: 999px;
  color: var(--tg-text-secondary);
  font-size: 15px;
  font-weight: 600;
  transition: background 0.15s, color 0.15s;
}
.nav a:hover {
  color: var(--tg-text);
  background: #f2f5f9;
}
.nav a.active {
  color: var(--tg-primary);
  background: var(--tg-primary-soft);
}

.right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.trip-btn {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 7px 16px 7px 14px;
  border: 1px solid var(--tg-border);
  border-radius: 999px;
  color: var(--tg-text);
  font-weight: 600;
  background: #fff;
  white-space: nowrap;
  transition: border-color 0.15s;
}
.trip-btn:hover {
  border-color: var(--tg-primary);
}
.trip-btn.bump .el-icon {
  animation: bump 0.6s ease;
}
@keyframes bump {
  0%,
  100% {
    transform: scale(1);
  }
  30% {
    transform: scale(1.35) rotate(-8deg);
  }
  60% {
    transform: scale(0.92);
  }
}
.login-link {
  color: var(--tg-text);
  font-weight: 600;
  padding: 0 4px;
}
.user {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 4px 10px 4px 4px;
  border: 1px solid var(--tg-border);
  border-radius: 999px;
  background: #fff;
  color: var(--tg-text);
  font-size: 14px;
  font-weight: 600;
  cursor: pointer;
}
.avatar {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  background: var(--tg-gradient);
  color: #fff;
  font-size: 12px;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.main {
  flex: 1;
}

.footer {
  background: var(--tg-navy);
  color: #c4ccd8;
  margin-top: 24px;
}
.footer-inner {
  max-width: var(--tg-page-width);
  margin: 0 auto;
  padding: 48px 16px 32px;
  display: grid;
  grid-template-columns: 2fr 1fr 1fr 1fr;
  gap: 32px;
}
.logo.light {
  color: #fff;
}
.logo.light .logo-text span {
  color: #5aa7ff;
}
.brand p {
  max-width: 300px;
  margin: 14px 0 0;
  line-height: 1.6;
}
.col {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.col h4 {
  margin: 0 0 4px;
  color: #fff;
  font-size: 14px;
}
.col a {
  color: #c4ccd8;
}
.col a:hover {
  color: #fff;
}
.pay {
  display: inline-flex;
  align-items: center;
  gap: 8px;
}
.footer-bottom {
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding: 16px;
  text-align: center;
  font-size: 12px;
  color: #8a95a8;
}

@media (max-width: 760px) {
  .inner {
    gap: 10px;
  }
  .logo-text {
    display: none;
  }
  .nav {
    gap: 2px;
  }
  .nav a {
    padding: 8px 10px;
  }
  .label,
  .signup {
    display: none;
  }
  .trip-btn {
    padding: 7px 12px;
  }
  .footer-inner {
    grid-template-columns: 1fr 1fr;
  }
  .brand {
    grid-column: span 2;
  }
}
</style>
