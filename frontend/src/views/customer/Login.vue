<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Message, Setting, User } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const formRef = ref()
const form = reactive({ email: '', password: '' })
const loading = ref(false)

const DEMO_ACCOUNTS = [
  { label: 'Customer demo', icon: User, email: 'andi@example.com', password: 'Customer@123' },
  { label: 'Admin demo', icon: Setting, email: 'admin@travelgo.com', password: 'Admin@123' },
]

const rules = {
  email: [
    { required: true, message: 'Please enter your email', trigger: 'blur' },
    { type: 'email', message: 'Please enter a valid email address', trigger: 'blur' },
  ],
  password: [
    { required: true, message: 'Please enter your password', trigger: 'blur' },
    { min: 8, max: 64, message: 'Password must be 8 to 64 characters', trigger: 'blur' },
  ],
}

function useDemo(account) {
  form.email = account.email
  form.password = account.password
  formRef.value?.clearValidate()
}

async function submit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    await auth.login(form.email.trim(), form.password)
    ElMessage.success(`Welcome back, ${auth.user.full_name}`)
    const target = route.query.redirect || (auth.isAdmin ? '/admin' : '/')
    router.push(target)
  } catch {
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell title="Welcome back" subtitle="Log in to see your trips and pay for your bookings.">
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @submit.prevent="submit">
      <el-form-item label="Email" prop="email">
        <el-input v-model="form.email" placeholder="you@example.com" autocomplete="email" :prefix-icon="Message" />
      </el-form-item>
      <el-form-item label="Password" prop="password">
        <el-input
          v-model="form.password"
          type="password"
          show-password
          autocomplete="current-password"
          :prefix-icon="Lock"
        />
      </el-form-item>
      <el-button type="primary" native-type="submit" :loading="loading" round class="full">Log in</el-button>
    </el-form>

    <p class="switch">
      No account yet?
      <RouterLink :to="{ path: '/register', query: route.query }">Create one</RouterLink>
    </p>

    <div class="demo">
      <span class="muted">Try a demo account</span>
      <div class="demo-buttons">
        <el-button v-for="a in DEMO_ACCOUNTS" :key="a.email" round :icon="a.icon" @click="useDemo(a)">{{ a.label }}</el-button>
      </div>
    </div>
  </AuthShell>
</template>

<style scoped>
.full {
  width: 100%;
  margin-top: 8px;
}
.switch {
  text-align: center;
  margin: 20px 0 0;
}
.demo {
  margin-top: 28px;
  padding: 14px;
  border-radius: var(--tg-radius);
  background: #f4f8ff;
  border: 1px dashed #cfe0fb;
  text-align: center;
}
.demo-buttons {
  display: flex;
  justify-content: center;
  gap: 8px;
  margin-top: 8px;
  flex-wrap: wrap;
}
</style>
