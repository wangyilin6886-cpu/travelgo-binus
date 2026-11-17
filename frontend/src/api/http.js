// =====================================================================
// api/http.js —— 所有请求共用的 Axios 实例
// 页面不直接用 axios，而是通过 api/ 目录下各文件里的函数发请求，这些函数都用这个实例。
// 它统一做三件事：
//   1. 每个请求自动带上登录令牌（JWT）；
//   2. 请求成功时直接返回后端的数据（response.data），页面里不用每次写 .data；
//   3. 请求失败时，在页面顶部弹出后端返回的错误信息（detail），页面里不用再写错误提示，
//      catch 里只需要做自己的收尾，比如关掉 loading。
// =====================================================================

import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { useAuthStore } from '@/stores/auth'

const http = axios.create({
  // 所有请求地址前面自动加 /api：写 http.get('/flights/search') 实际请求的是 /api/flights/search。
  // 开发时 Vite 把 /api 开头的请求转发给 8000 端口的后端（见 vite.config.js）
  baseURL: '/api',
  // 15 秒没有响应就算失败
  timeout: 15000,
  // 数组参数的写法：{ ids: [1, 2] } 拼成 ?ids=1&ids=2（FastAPI 能识别的格式），
  // 而不是 axios 默认的 ?ids[]=1&ids[]=2
  paramsSerializer: { indexes: null },
})

// ---------- 请求拦截器：每个请求发出之前执行 ----------
http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  // 已登录就在请求头里带上令牌，后端靠它知道「是谁在请求」
  if (auth.token) config.headers.Authorization = `Bearer ${auth.token}`
  return config
})

// ---------- 响应拦截器：每个响应回来之后执行 ----------
http.interceptors.response.use(
  // 成功（状态码 2xx）：只把后端返回的数据交给页面
  (response) => response.data,

  // 失败：统一处理错误
  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    const url = error.config?.url || ''

    // 401 = 没登录或登录过期：清掉本地的登录状态，跳到登录页，登录后再回到当前页面。
    // 两种情况例外，只提示不跳转：
    //   - 登录接口本身返回 401（密码错误）：用户就在登录页，跳转会让地址里的 redirect 越套越长；
    //   - 当前已经在登录页。
    if (status === 401 && !url.startsWith('/auth/login')) {
      useAuthStore().logout()
      const current = router.currentRoute.value
      if (current.path !== '/login') {
        router.push({ path: '/login', query: { redirect: current.fullPath } })
      }
    }

    // 调用时传了 { silent: true } 的请求不弹提示（页面自己处理）
    if (!error.config?.silent) {
      ElMessage.error(errorMessage(status, detail))
    }
    // 继续把错误抛给页面，页面的 catch 可以做收尾
    return Promise.reject(error)
  },
)

// 把错误变成给用户看的一句话
function errorMessage(status, detail) {
  // 后端的错误信息是字符串时直接显示，例如 "Not enough seats left on this flight"
  if (typeof detail === 'string') return detail
  // 422 是 FastAPI 自动返回的参数格式错误，detail 是一个数组，逐条显示太乱，给一句概括
  if (status === 422) return 'Please check the information you entered'
  // 根本没有收到响应：后端没启动或网络断了
  if (!status) return 'Cannot reach the server'
  // 502/503/504：开发时通常是后端没启动，Vite 代理连不上 8000 端口
  if (status >= 502) return 'The server is not available, please try again later'
  return `Request failed (${status})`
}

export default http
