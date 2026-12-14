<script setup>
import PlaneIcon from '@/components/PlaneIcon.vue'
import { HERO_IMAGE, PERKS } from '@/utils/brand'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
})
</script>

<template>
  <div class="auth-page tg-customer">
    <aside class="auth-aside" :style="{ backgroundImage: `url(${HERO_IMAGE})` }">
      <div class="shade" />
      <div class="aside-inner">
        <RouterLink to="/" class="logo light">
          <span class="logo-mark"><el-icon><PlaneIcon /></el-icon></span>
          <span class="logo-text">Travel<span>Go</span></span>
        </RouterLink>
        <div>
          <h2>Your next trip<br />starts here.</h2>
          <ul class="perks">
            <li v-for="p in PERKS.slice(0, 3)" :key="p.title">
              <span class="perk-icon"><el-icon><component :is="p.icon" /></el-icon></span>
              <div>
                <strong>{{ p.title }}</strong>
                <span>{{ p.text }}</span>
              </div>
            </li>
          </ul>
        </div>
        <p class="aside-foot">© 2026 TravelGo</p>
      </div>
    </aside>

    <main class="auth-main">
      <div class="auth-card">
        <RouterLink to="/" class="logo mobile-only">
          <span class="logo-mark"><el-icon><PlaneIcon /></el-icon></span>
          <span class="logo-text">Travel<span>Go</span></span>
        </RouterLink>
        <h1>{{ title }}</h1>
        <p v-if="subtitle" class="subtitle">{{ subtitle }}</p>
        <slot />
      </div>
    </main>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: 100vh;
  display: grid;
  grid-template-columns: 45% 1fr;
  background: #fff;
}

.auth-aside {
  position: relative;
  background-size: cover;
  background-position: center;
  color: #fff;
}
.shade {
  position: absolute;
  inset: 0;
  background: linear-gradient(160deg, rgba(10, 108, 255, 0.55) 0%, rgba(6, 22, 48, 0.88) 70%);
}
.aside-inner {
  position: relative;
  height: 100%;
  padding: 40px 48px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.aside-inner h2 {
  margin: 0 0 28px;
  font-size: 40px;
  line-height: 1.1;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.perks {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 18px;
}
.perks li {
  display: flex;
  gap: 14px;
  align-items: flex-start;
}
.perks strong {
  display: block;
}
.perks span {
  opacity: 0.8;
  font-size: 13px;
}
.perk-icon {
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.16);
  border: 1px solid rgba(255, 255, 255, 0.28);
  font-size: 18px;
}
.aside-foot {
  margin: 0;
  opacity: 0.6;
  font-size: 12px;
}

.logo {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--tg-text);
}
.logo.light {
  color: #fff;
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
}
.logo-mark .el-icon {
  transform: rotate(45deg);
}
.logo-text {
  font-size: 21px;
  font-weight: 800;
}
.logo-text span {
  color: var(--tg-primary);
}
.logo.light .logo-text span {
  color: #8cc2ff;
}
.mobile-only {
  display: none;
  margin-bottom: 24px;
}

.auth-main {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 24px;
}
.auth-card {
  width: 100%;
  max-width: 420px;
}
.auth-card h1 {
  margin: 0;
  font-size: 30px;
  font-weight: 800;
  letter-spacing: -0.02em;
}
.subtitle {
  margin: 6px 0 26px;
  color: var(--tg-text-secondary);
}

@media (max-width: 860px) {
  .auth-page {
    grid-template-columns: 1fr;
  }
  .auth-aside {
    display: none;
  }
  .mobile-only {
    display: inline-flex;
  }
}
</style>
