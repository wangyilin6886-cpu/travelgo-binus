
import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { useAuthStore } from '@/stores/auth'

const http = axios.create({
  baseURL: '/api',
  timeout: 15000,
  paramsSerializer: { indexes: null },
})

http.interceptors.request.use((config) => {
  const auth = useAuthStore()
  if (auth.token) config.headers.Authorization = `Bearer ${auth.token}`
  return config
})

http.interceptors.response.use(
  (response) => response.data,

  (error) => {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    const url = error.config?.url || ''

    if (status === 401 && !url.startsWith('/auth/login')) {
      useAuthStore().logout()
      const current = router.currentRoute.value
      if (current.path !== '/login') {
        router.push({ path: '/login', query: { redirect: current.fullPath } })
      }
    }

    if (!error.config?.silent) {
      ElMessage.error(errorMessage(status, detail))
    }
    return Promise.reject(error)
  },
)

function errorMessage(status, detail) {
  if (typeof detail === 'string') return detail
  if (status === 422) return 'Please check the information you entered'
  if (!status) return 'Cannot reach the server'
  if (status >= 502) return 'The server is not available, please try again later'
  return `Request failed (${status})`
}

export default http
