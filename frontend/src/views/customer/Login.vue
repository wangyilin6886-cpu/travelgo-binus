<!--
  Login.vue —— 登录页（地址 /login）
  外框用 AuthShell（左边大图、右边表单）。输入邮箱和密码登录。登录成功后：
    - 地址里有 redirect 参数（从需要登录的页面被送过来的）→ 回到那个页面；
    - 没有 → 管理员进后台 /admin，客户回首页。
  前端先检查邮箱格式和密码长度，格式不对时不发请求。
  表单下面有两个「演示账号」按钮，点一下自动填好邮箱和密码，答辩演示时不用手打。
-->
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

// formRef 指向页面上的 el-form 组件，用来调用它的 validate() 检查输入
const formRef = ref()
const form = reactive({ email: '', password: '' })
// 登录请求进行中：按钮显示转圈、不能重复点击
const loading = ref(false)

// 演示账号（种子数据 02_seed.sql 里的账号），正式上线前删掉
const DEMO_ACCOUNTS = [
  { label: 'Customer demo', icon: User, email: 'andi@example.com', password: 'Customer@123' },
  { label: 'Admin demo', icon: Setting, email: 'admin@travelgo.com', password: 'Admin@123' },
]

// 表单校验规则：每个字段一组规则，trigger: 'blur' 表示离开输入框时检查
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

// 点演示账号：填进表单，并清掉之前的校验提示
function useDemo(account) {
  form.email = account.email
  form.password = account.password
  formRef.value?.clearValidate()
}

async function submit() {
  // validate() 校验不通过会抛出异常，catch 后直接返回（错误提示 Element Plus 会显示在输入框下面）
  try {
    await formRef.value.validate()
  } catch {
    return
  }
  loading.value = true
  try {
    await auth.login(form.email.trim(), form.password)
    ElMessage.success(`Welcome back, ${auth.user.full_name}`)
    // 有 redirect 就回去，没有就按角色决定去哪
    const target = route.query.redirect || (auth.isAdmin ? '/admin' : '/')
    router.push(target)
  } catch {
    // 密码错误等情况，http.js 已经弹出了后端的错误信息，这里只需要停止转圈
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <AuthShell title="Welcome back" subtitle="Log in to see your trips and pay for your bookings.">
    <!-- label-position="top"：标签在输入框上方；@submit.prevent：按回车提交，不刷新页面 -->
    <el-form ref="formRef" :model="form" :rules="rules" label-position="top" size="large" @submit.prevent="submit">
      <el-form-item label="Email" prop="email">
        <el-input v-model="form.email" placeholder="you@example.com" autocomplete="email" :prefix-icon="Message" />
      </el-form-item>
      <el-form-item label="Password" prop="password">
        <!-- show-password：输入框右边有个小眼睛，可以切换显示密码 -->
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
      <!-- 把 redirect 带去注册页，注册完也能回到原来要去的页面 -->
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
/* 演示账号：浅蓝底的小框 */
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
