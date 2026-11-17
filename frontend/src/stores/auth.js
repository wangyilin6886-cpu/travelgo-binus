// =====================================================================
// stores/auth.js —— 登录状态（Pinia store）
// 保存当前登录用户的令牌（token）和基本信息，所有页面共用：
//   导航栏显示用户名、路由守卫判断是否登录、http.js 给请求带上令牌，读的都是这里。
// 令牌和用户信息同时存进浏览器的 localStorage，刷新页面后还在，不用重新登录。
// =====================================================================

import { defineStore } from 'pinia'
import { login as loginApi } from '@/api/auth'

// 从 localStorage 读出上次保存的用户信息；没有或内容坏了就当没登录
function savedUser() {
  try {
    return JSON.parse(localStorage.getItem('user') || 'null')
  } catch {
    return null
  }
}

export const useAuthStore = defineStore('auth', {
  // state：这个 store 保存的数据
  state: () => ({
    token: localStorage.getItem('token') || '',   // 后端登录时发的 JWT 令牌
    user: savedUser(),                            // { user_id, email, full_name, phone, role }
  }),

  // getters：根据 state 算出来的值，用法和普通属性一样，例如 auth.isLoggedIn
  getters: {
    // 有令牌就算已登录（令牌过期时，下一次请求会收到 401，http.js 会自动登出）
    isLoggedIn: (state) => !!state.token,
    // 是不是管理员：决定能不能进后台
    isAdmin: (state) => state.user?.role === 'admin',
  },

  // actions：修改 state 的方法
  actions: {
    // 登录：调用后端接口，成功后保存令牌和用户信息；失败时 http.js 会弹出错误，这里继续抛给登录页
    async login(email, password) {
      const data = await loginApi(email, password)
      this.token = data.access_token
      this.setUser(data.user)
      localStorage.setItem('token', this.token)
    },

    // 更新用户信息（登录时、修改个人资料后调用），同时存进 localStorage
    setUser(user) {
      this.user = user
      localStorage.setItem('user', JSON.stringify(user))
    },

    // 退出登录：清空内存里和 localStorage 里的登录信息
    logout() {
      this.token = ''
      this.user = null
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    },
  },
})
