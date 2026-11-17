<!--
  Register.vue —— 注册页（地址 /register）
  外框用 AuthShell（左边大图、右边表单）。填写邮箱、密码（两次）、姓名、电话注册客户账号。
  注册成功后用同样的邮箱密码自动登录，省得客户再输一遍；
  地址里有 redirect 参数就回到那个页面，没有就回首页。
  注册只能得到客户账号，管理员账号只在测试数据里建。
-->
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

// 自定义校验：确认密码必须和密码一样。callback() 不带参数表示通过，带一个 Error 表示不通过
function checkConfirm(rule, value, callback) {
  if (value !== form.password) callback(new Error('The two passwords do not match'))
  else callback()
}

const rules = {
  email: [
    { required: true, message: 'Please enter your email', trigger: 'blur' },
    { type: 'email', message: 'Please enter a valid email address', trigger: 'blur' },
  ],
  // bcrypt 只接受 72 字节以内的密码，所以限制在 8–64 位（和后端一致）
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
    // 只发后端需要的字段，确认密码不发；电话没填就发 null
    await register({ email, password: form.password, full_name: form.full_name.trim(), phone: form.phone || null })
    await auth.login(email, form.password)
    ElMessage.success('Your account is ready')
    router.push(route.query.redirect || '/')
  } catch {
    // 邮箱已注册（409）等错误，http.js 已经弹出提示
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
      <!-- 两个密码框并排（窄屏时自动变成上下） -->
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
