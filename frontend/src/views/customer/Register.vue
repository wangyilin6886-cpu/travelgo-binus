<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Message, Phone, User } from '@element-plus/icons-vue'
import AuthShell from '@/components/AuthShell.vue'
import { register } from '@/api/auth'
import { useAuthStore } from '@/stores/auth'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const formRef = ref()
const form = reactive({ email: '', password: '', confirm: '', full_name: '', phone: '' })
const loading = ref(false)

function checkConfirm(rule, value, callback) {
  if (value !== form.password) callback(new Error('The two passwords do not match'))
  else callback()
}

const rules = {
  email: [
    { required: true, message: 'Please enter your email', trigger: 'blur' },
    { type: 'email', message: 'Please enter a valid email address', trigger: 'blur' },
  ],
  password: [
    { required: true, message: 'Please choose a password', trigger: 'blur' },
    { min: 8, max: 64, message: 'Password must be 8 to 64 characters', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: 'Please enter the password again', trigger: 'blur' },
    { validator: checkConfirm, trigger: 'blur' },
  ],
  full_name: [
    { required: true, message: 'Please enter your full name', trigger: 'blur' },
    { min: 2, max: 100, message: 'Name must be 2 to 100 characters', trigger: 'blur' },
  ],
  phone: [{ max: 20, message: 'Phone number is too long', trigger: 'blur' }],
}

async function submit() {
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    const email = form.email.trim()
    await register({ email, password: form.password, full_name: form.full_name.trim(), phone: form.phone || null })
    await auth.login(email, form.password)
    ElMessage.success('Your account is ready')
    router.push(route.query.redirect || '/')
  } catch {
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell title="Create your account" subtitle="Book flights, hotels and tours in one trip.">
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @submit.prevent="submit">
      <el-form-item label="Full name" prop="full_name">
        <el-input v-model="form.full_name" autocomplete="name" :prefix-icon="User" />
      </el-form-item>
      <el-form-item label="Email" prop="email">
        <el-input v-model="form.email" placeholder="you@example.com" autocomplete="email" :prefix-icon="Message" />
      </el-form-item>
      <el-form-item label="Phone (optional)" prop="phone">
        <el-input v-model="form.phone" placeholder="0812..." autocomplete="tel" :prefix-icon="Phone" />
      </el-form-item>
      <div class="two">
        <el-form-item label="Password" prop="password">
          <el-input v-model="form.password" type="password" show-password autocomplete="new-password" :prefix-icon="Lock" />
        </el-form-item>
        <el-form-item label="Confirm password" prop="confirm">
          <el-input v-model="form.confirm" type="password" show-password autocomplete="new-password" :prefix-icon="Lock" />
        </el-form-item>
      </div>
      <el-button type="primary" native-type="submit" :loading="loading" round class="full">Create account</el-button>
    </el-form>
    <p class="switch">
      Already have an account?
      <RouterLink :to="{ path: '/login', query: route.query }">Log in</RouterLink>
    </p>
  </AuthShell>
</template>

<style scoped>
.two {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0 14px;
}
.full {
  width: 100%;
  margin-top: 8px;
}
.switch {
  text-align: center;
  margin: 20px 0 0;
}
@media (max-width: 480px) {
  .two {
    grid-template-columns: 1fr;
  }
}
</style>
