import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

const TOKEN_KEY = 'merchant_token'
const USER_KEY = 'merchant_user'

// 开发环境经 vite proxy 转发到 FastAPI（见 vite.config.js）
const request = axios.create({ baseURL: '/api/v1', timeout: 10000 })

// 图片 URL 归一化：外链原样返回；后端相对路径（/uploads/...）拼代理前缀
export function fileUrl(u) {
  if (!u) return ''
  if (/^https?:\/\//i.test(u)) return u
  return u.startsWith('/') ? u : `/uploads/${u}`
}

request.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

request.interceptors.response.use(
  (resp) => resp.data,
  (err) => {
    const data = err.response?.data
    if (err.response?.status === 401) {
      clearAuth()
      router.push('/login')
    }
    if (data?.message) ElMessage.error(data.message)
    return Promise.reject(data || { code: -1, message: err.message })
  }
)

export function saveAuth(token, user) {
  localStorage.setItem(TOKEN_KEY, token)
  localStorage.setItem(USER_KEY, JSON.stringify(user || {}))
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function getUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || '{}')
  } catch {
    return {}
  }
}

export const api = {
  // 认证（与全系统共用 /auth/login，商家后台仅接受 role=merchant）
  login: (username, password) => request.post('/auth/login', { username, password }),

  // 店铺概览
  profile: () => request.get('/merchant/profile'),

  // 商品管理
  products: (params) => request.get('/merchant/products', { params }),
  createProduct: (body) => request.post('/merchant/products', body),
  updateProduct: (id, body) => request.patch(`/merchant/products/${id}`, body),
  categories: () => request.get('/categories'),

  // 订单发货
  orders: (params) => request.get('/merchant/orders', { params }),
  shipOrder: (id) => request.post(`/merchant/orders/${id}/ship`),

  // 退款审核
  refunds: (params) => request.get('/merchant/refunds', { params }),
  approveRefund: (id) => request.post(`/merchant/refunds/${id}/approve`),
  rejectRefund: (id, reason) => request.post(`/merchant/refunds/${id}/reject`, { reason }),
  confirmReturn: (id) => request.post(`/merchant/refunds/${id}/confirm-return`),

  chats: (params) => request.get('/merchant/chats', { params }),
  chatDetail: (id) => request.get(`/merchant/chats/${id}`),
  chatReply: (id, body) => request.post(`/merchant/chats/${id}/messages`, body),

  // 官方客服（商家也可以联系平台客服咨询问题）
  csSession: () => request.get('/cs/session'),
  csStart: () => request.post('/cs/session'),
  csDetail: (id) => request.get(`/cs/sessions/${id}`),
  csSend: (id, body) => request.post(`/cs/sessions/${id}/messages`, body),
  csClose: (id) => request.post(`/cs/sessions/${id}/close`),

  activities: () => request.get('/merchant/activities'),
  activityDetail: (id) => request.get(`/merchant/activities/${id}`),
  enrollActivity: (id, body) => request.put(`/merchant/activities/${id}/enroll`, body),
  withdrawActivity: (id) => request.post(`/merchant/activities/${id}/withdraw`),
}
