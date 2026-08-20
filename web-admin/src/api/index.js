import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({
  baseURL: '/api/v1',
  timeout: 10000,
})

// 图片 URL 处理：外链直接返回，后端相对路径拼接
export function fileUrl(u) {
  if (!u) return ''
  if (/^https?:\/\//i.test(u)) return u
  return u.startsWith('/') ? u : `/uploads/${u}`
}

// 请求拦截器：添加 token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('admin_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// 响应拦截器：统一错误处理
api.interceptors.response.use(
  (response) => {
    const { data } = response
    if (data.code === 0) {
      return data
    } else {
      ElMessage.error(data.message || '请求失败')
      return Promise.reject(data)
    }
  },
  (error) => {
    if (error.response) {
      const { status, data } = error.response
      if (status === 401) {
        ElMessage.error('未登录或登录已过期')
        localStorage.removeItem('admin_token')
        localStorage.removeItem('admin_user')
        window.location.href = '/login'
      } else if (status === 403) {
        ElMessage.error('权限不足')
      } else {
        const msg = data?.detail || data?.message || '请求失败'
        ElMessage.error(typeof msg === 'string' ? msg : JSON.stringify(msg))
      }
    } else {
      ElMessage.error('网络错误')
    }
    return Promise.reject(error)
  }
)

// ========== 认证相关 ==========
export const login = (data) => api.post('/auth/login', data)
export const getMe = () => api.get('/users/me')

// ========== 用户管理 ==========
export const getUserList = (params) => api.get('/admin/users', { params })
export const getUserDetail = (id) => api.get(`/admin/users/${id}`)
export const updateUserStatus = (id, data) => api.patch(`/admin/users/${id}/status`, data)

// ========== 退款仲裁 ==========
export const getRefundList = (params) => api.get('/admin/refunds', { params })
export const getRefundDetail = (id) => api.get(`/admin/refunds/${id}`)
export const arbitrateRefund = (id, data) => api.post(`/admin/refunds/${id}/arbitrate`, data)

// ========== 数据看板 ==========
export const getDashboardStats = () => api.get('/admin/dashboard/stats')

// ========== 商家管理 ==========
export const getMerchantList = (params) => api.get('/admin/merchants', { params })

// ========== 订单管理 ==========
export const getOrderList = (params) => api.get('/admin/orders', { params })

export const getActivityList = () => api.get('/admin/activities')
export const getActivityDetail = (id) => api.get(`/admin/activities/${id}`)
export const getActivityEnrollments = () => api.get('/admin/activities/enrollments')
export const inviteActivityMerchants = (id, data) =>
  api.post(`/admin/activities/${id}/invite`, data)
export const reviewActivityEnrollment = (activityId, enrollmentId, data) =>
  api.post(`/admin/activities/${activityId}/enrollments/${enrollmentId}/review`, data)

// ========== 官方客服 ==========
export const getCsSessions = (params) => api.get('/admin/cs/sessions', { params })
export const getCsSession = (id) => api.get(`/admin/cs/sessions/${id}`)
export const replyCsSession = (id, data) => api.post(`/admin/cs/sessions/${id}/messages`, data)

// ========== 操作日志 ==========
export const getAdminLogs = (params) => api.get('/admin/logs', { params })

export default api
