<!--
  Profile.vue —— 个人资料（地址 /profile，需要登录）
  上面是资料卡：圆形头像（名字首字母）、姓名、邮箱、账号类型，右边一个去「我的订单」的按钮；
  下面两张卡片并排：
    1. 基本资料：修改姓名和电话（邮箱是登录名，只显示不能改）；保存后导航栏上的名字也跟着变；
    2. 修改密码：先输入旧密码，再输两遍新密码（8–64 位）。
-->
<script setup>
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, Tickets, User } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import { getMe, updateProfile, changePassword } from '@/api/auth'
import { initials } from '@/utils/format'

const router = useRouter()
const auth = useAuthStore()

// ---------- 基本资料 ----------
const profileRef = ref()
const profile = reactive({ email: '', full_name: '', phone: '' })
const savingProfile = ref(false)

const profileRules = {
  full_name: [
    { required: true, message: 'Please enter your full name', trigger: 'blur' },
    { min: 2, max: 100, message: '2 to 100 characters', trigger: 'blur' },
  ],
  phone: [{ max: 20, message: 'Phone number is too long', trigger: 'blur' }],
}

// 把用户信息填进表单
function fill(user) {
  profile.email = user?.email || ''
  profile.full_name = user?.full_name || ''
  profile.phone = user?.phone || ''
}

onMounted(async () => {
  fill(auth.user) // 先用本地保存的信息填上，页面马上有内容
  try {
    const me = await getMe() // 再从后端取最新的
    auth.setUser(me)
    fill(me)
  } catch {
    // 取不到就继续用本地的
  }
})

async function saveProfile() {
  try {
    await profileRef.value.validate()
  } catch {
    return
  }
  savingProfile.value = true
  try {
    const user = await updateProfile({ full_name: profile.full_name.trim(), phone: profile.phone || null })
    auth.setUser(user) // 更新登录状态里的用户信息，导航栏的名字跟着变
    ElMessage.success('Profile saved')
  } catch {
    // http.js 已提示
  } finally {
    savingProfile.value = false
  }
}

// ---------- 修改密码 ----------
const passwordRef = ref()
const password = reactive({ old: '', new: '', confirm: '' })
const savingPassword = ref(false)

const passwordRules = {
  old: [{ required: true, message: 'Please enter your current password', trigger: 'blur' }],
  new: [
    { required: true, message: 'Please enter a new password', trigger: 'blur' },
    { min: 8, max: 64, message: 'Password must be 8 to 64 characters', trigger: 'blur' },
  ],
  confirm: [
    { required: true, message: 'Please enter the new password again', trigger: 'blur' },
    {
      // 自定义校验：两次新密码要一样
      validator: (rule, value, callback) =>
        value === password.new ? callback() : callback(new Error('The two passwords do not match')),
      trigger: 'blur',
    },
  ],
}

async function savePassword() {
  try {
    await passwordRef.value.validate()
  } catch {
    return
  }
  savingPassword.value = true
  try {
    await changePassword(password.old, password.new)
    ElMessage.success('Password changed')
    passwordRef.value.resetFields() // 清空三个输入框
  } catch {
    // 旧密码不对（后端返回 400），http.js 已提示
  } finally {
    savingPassword.value = false
  }
}
</script>

<template>
  <div class="page narrow">
    <!-- 资料卡 -->
    <section class="hero-card surface">
      <span class="avatar">{{ initials(auth.user?.full_name) }}</span>
      <div class="who">
        <h1>{{ auth.user?.full_name }}</h1>
        <span class="muted">{{ auth.user?.email }}</span>
        <span class="chip blue role">{{ auth.isAdmin ? 'Administrator' : 'Customer account' }}</span>
      </div>
      <el-button round :icon="Tickets" @click="router.push('/my-bookings')">My bookings</el-button>
    </section>

    <div class="cards">
      <section class="card surface">
        <h3 class="card-title"><el-icon><User /></el-icon>Personal details</h3>
        <el-form ref="profileRef" :model="profile" :rules="profileRules" label-position="top" @submit.prevent="saveProfile">
          <el-form-item label="Email (used to log in)">
            <el-input v-model="profile.email" disabled />
          </el-form-item>
          <el-form-item label="Full name" prop="full_name">
            <el-input v-model="profile.full_name" />
          </el-form-item>
          <el-form-item label="Phone" prop="phone">
            <el-input v-model="profile.phone" />
          </el-form-item>
          <el-button type="primary" round native-type="submit" :loading="savingProfile">Save changes</el-button>
        </el-form>
      </section>

      <section class="card surface">
        <h3 class="card-title"><el-icon><Lock /></el-icon>Change password</h3>
        <el-form ref="passwordRef" :model="password" :rules="passwordRules" label-position="top" @submit.prevent="savePassword">
          <el-form-item label="Current password" prop="old">
            <el-input v-model="password.old" type="password" show-password autocomplete="current-password" />
          </el-form-item>
          <el-form-item label="New password" prop="new">
            <el-input v-model="password.new" type="password" show-password autocomplete="new-password" />
          </el-form-item>
          <el-form-item label="Confirm new password" prop="confirm">
            <el-input v-model="password.confirm" type="password" show-password autocomplete="new-password" />
          </el-form-item>
          <el-button type="primary" round native-type="submit" :loading="savingPassword">Change password</el-button>
        </el-form>
      </section>
    </div>
  </div>
</template>

<style scoped>
.narrow {
  max-width: 960px;
}
/* 资料卡：左边大头像，中间名字和邮箱，右边按钮；背景一点浅蓝渐变 */
.hero-card {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 24px 26px;
  margin-bottom: 20px;
  background: linear-gradient(120deg, #ffffff 0%, #eef5ff 100%);
}
.avatar {
  width: 72px;
  height: 72px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--tg-gradient);
  color: #fff;
  font-size: 26px;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 10px 24px rgba(10, 108, 255, 0.3);
}
.who {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 2px;
}
.who h1 {
  margin: 0;
  font-size: 24px;
  font-weight: 800;
}
.role {
  margin-top: 6px;
}
/* 两张卡片并排，窄屏时上下排 */
.cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 20px;
  align-items: start;
}
.card {
  padding: 22px 24px;
}
.card h3 {
  margin: 0 0 16px;
  font-size: 17px;
}
@media (max-width: 760px) {
  .cards {
    grid-template-columns: 1fr;
  }
  .hero-card {
    flex-wrap: wrap;
  }
}
</style>
