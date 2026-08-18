// H5 默认 localhost；小程序/APP 请改为局域网 IP
const BASE_URL = 'http://127.0.0.1:8000/api/v1'
export { BASE_URL }
export const FILE_ORIGIN = 'http://127.0.0.1:8000'

export function fileUrl(u) {
  if (!u) return ''
  if (/^https?:\/\//i.test(u)) return u
  if (String(u).startsWith('/')) return FILE_ORIGIN + u
  return `${FILE_ORIGIN}/uploads/${u}`
}

export function getToken() {
  return uni.getStorageSync('token') || ''
}

export function setAuth(token, user) {
  uni.setStorageSync('token', token || '')
  if (user) uni.setStorageSync('user', user)
}

export function clearAuth() {
  uni.removeStorageSync('token')
  uni.removeStorageSync('user')
}

export function getUser() {
  return uni.getStorageSync('user') || null
}

export function request(options = {}) {
  const token = getToken()
  const header = {
    'Content-Type': 'application/json',
    ...(options.header || {}),
  }
  if (token) header.Authorization = `Bearer ${token}`

  let data = options.data
  if (data && typeof data === 'object') {
    data = Object.fromEntries(
      Object.entries(data).filter(([, v]) => v !== undefined && v !== null && v !== '')
    )
  }

  return new Promise((resolve, reject) => {
    uni.request({
      url: `${BASE_URL}${options.url}`,
      method: options.method || 'GET',
      data,
      header,
      success: (res) => {
        const body = res.data
        if (res.statusCode === 401 || (body && body.code === 401)) {
          clearAuth()
          uni.showToast({ title: '请先登录', icon: 'none' })
          setTimeout(() => {
            uni.navigateTo({ url: '/pages/auth/login' })
          }, 400)
          reject(body || { message: '未登录' })
          return
        }
        if (res.statusCode >= 400) {
          let msg = '请求失败'
          if (body) {
            if (typeof body.detail === 'object' && body.detail?.message) msg = body.detail.message
            else if (typeof body.detail === 'string') msg = body.detail
            else if (Array.isArray(body.detail) && body.detail[0]?.msg) {
              msg = body.detail[0].msg.replace(/^Value error,\s*/i, '')
            }
            else if (body.message) msg = body.message
          }
          uni.showToast({ title: String(msg), icon: 'none' })
          reject(body || { message: msg })
          return
        }
        if (body && body.code !== 0) {
          uni.showToast({ title: body.message || '请求失败', icon: 'none' })
          reject(body)
          return
        }
        resolve(body)
      },
      fail: (err) => {
        uni.showToast({ title: '网络错误', icon: 'none' })
        reject(err)
      },
    })
  })
}

export const api = {
  login: (data) => request({ url: '/auth/login', method: 'POST', data }),
  register: (data) => request({ url: '/auth/register', method: 'POST', data }),
  forgotPassword: (data) => request({ url: '/auth/forgot-password', method: 'POST', data }),
  me: () => request({ url: '/users/me' }),
  updateMe: (data) => request({ url: '/users/me', method: 'PATCH', data }),
  myStats: () => request({ url: '/users/me/stats' }),
  addressList: () => request({ url: '/addresses' }),
  addressCreate: (data) => request({ url: '/addresses', method: 'POST', data }),
  addressUpdate: (id, data) => request({ url: `/addresses/${id}`, method: 'PATCH', data }),
  addressDelete: (id) => request({ url: `/addresses/${id}`, method: 'DELETE' }),
  categories: () => request({ url: '/categories' }),
  products: (params = {}) =>
    request({
      url: '/products',
      data: params,
    }),
  productsRecommend: (params = {}) =>
    request({
      url: '/products/recommend',
      data: params,
    }),
  activities: () => request({ url: '/activities' }),
  activityDetail: (id, params = {}) =>
    request({ url: `/activities/${id}`, data: params }),
  activityCheckin: (id) =>
    request({ url: `/activities/${id}/checkin`, method: 'POST' }),
  activityClaim: (id, couponId) =>
    request({ url: `/activities/${id}/coupons/${couponId}/claim`, method: 'POST' }),
  activityNewcomerClaim: (id) =>
    request({ url: `/activities/${id}/newcomer/claim`, method: 'POST' }),
  activityProducts: (id, params = {}) =>
    request({ url: `/activities/${id}/products`, data: params }),
  activityRemind: (id, data) =>
    request({ url: `/activities/${id}/remind`, method: 'POST', data }),
  myCoupons: (params = {}) => request({ url: '/users/me/coupons', data: params }),
  searchLog: (data) => request({ url: '/search/logs', method: 'POST', data }),
  productDetail: (id) => request({ url: `/products/${id}` }),
  merchantDetail: (id) => request({ url: `/merchants/${id}` }),
  merchants: (params = {}) => request({ url: '/merchants', data: params }),
  merchantProducts: (id, params = {}) =>
    request({ url: `/merchants/${id}/products`, data: params }),
  productReviews: (id, params = {}) =>
    request({ url: `/products/${id}/reviews`, data: params }),
  reviewEligibility: (id) => request({ url: `/products/${id}/reviews/eligibility` }),
  createReview: (id, data) =>
    request({ url: `/products/${id}/reviews`, method: 'POST', data }),
  cartList: () => request({ url: '/cart' }),
  cartAdd: (data) => request({ url: '/cart', method: 'POST', data }),
  cartUpdate: (id, data) => request({ url: `/cart/${id}`, method: 'PATCH', data }),
  cartDelete: (id) => request({ url: `/cart/${id}`, method: 'DELETE' }),
  orderCreate: (data) => request({ url: '/orders', method: 'POST', data }),
  orderList: (params = {}) => request({ url: '/orders', data: params }),
  orderDetail: (id) => request({ url: `/orders/${id}` }),
  orderPay: (id) => request({ url: `/orders/${id}/pay`, method: 'POST' }),
  orderConfirm: (id) => request({ url: `/orders/${id}/confirm`, method: 'POST' }),
  refundCreate: (data) => request({ url: '/refunds', method: 'POST', data }),
  refundList: () => request({ url: '/refunds' }),
  refundUrge: (id) => request({ url: `/refunds/${id}/urge`, method: 'POST' }),
  refundReturn: (id, data) => request({ url: `/refunds/${id}/return`, method: 'POST', data }),
  refundArbitrate: (id) => request({ url: `/refunds/${id}/arbitrate`, method: 'POST' }),
  csCurrent: () => request({ url: '/cs/session' }),
  csStart: () => request({ url: '/cs/session', method: 'POST' }),
  csSessions: (params = {}) => request({ url: '/cs/sessions', data: params }),
  csSession: (id) => request({ url: `/cs/sessions/${id}` }),
  csSend: (id, data) => request({ url: `/cs/sessions/${id}/messages`, method: 'POST', data }),
  csClose: (id) => request({ url: `/cs/sessions/${id}/close`, method: 'POST' }),
  inboxUnread: () => request({ url: '/inbox/unread' }),
  inboxConversations: () => request({ url: '/inbox/conversations' }),
  inboxDeleteConv: (kind, id) =>
    request({ url: `/inbox/conversations/${kind}/${id}`, method: 'DELETE' }),
  inboxOpenChat: (merchantId) =>
    request({ url: `/inbox/chats/merchants/${merchantId}`, method: 'POST' }),
  inboxChat: (id) => request({ url: `/inbox/chats/${id}` }),
  inboxSend: (id, data) =>
    request({ url: `/inbox/chats/${id}/messages`, method: 'POST', data }),
  inboxInteractions: (params = {}) => request({ url: '/inbox/interactions', data: params }),
  inboxReadInteract: (id) =>
    request({ url: `/inbox/interactions/${id}/read`, method: 'POST' }),
  inboxDeleteInteract: (id) =>
    request({ url: `/inbox/interactions/${id}`, method: 'DELETE' }),
  inboxReplyInteract: (id, data) =>
    request({ url: `/inbox/interactions/${id}/reply`, method: 'POST', data }),
  inboxReminders: (params = {}) => request({ url: '/inbox/reminders', data: params }),
  inboxReadReminder: (id) =>
    request({ url: `/inbox/reminders/${id}/read`, method: 'POST' }),
  inboxDeleteReminder: (id) =>
    request({ url: `/inbox/reminders/${id}`, method: 'DELETE' }),
  reviewLike: (productId, reviewId) =>
    request({ url: `/products/${productId}/reviews/${reviewId}/like`, method: 'POST' }),
  reviewComment: (productId, reviewId, data) =>
    request({ url: `/products/${productId}/reviews/${reviewId}/comments`, method: 'POST', data }),
  reviewAppend: (productId, reviewId, data) =>
    request({ url: `/products/${productId}/reviews/${reviewId}/append`, method: 'POST', data }),
}

export function uploadImage(filePath) {
  return new Promise((resolve, reject) => {
    uni.uploadFile({
      url: `${BASE_URL}/uploads`,
      filePath,
      name: 'file',
      header: { Authorization: `Bearer ${getToken()}` },
      success: (res) => {
        let body = res.data
        try {
          if (typeof body === 'string') body = JSON.parse(body)
        } catch (e) {
          reject(e)
          return
        }
        if (res.statusCode === 401 || body?.code === 401) {
          clearAuth()
          uni.showToast({ title: '请先登录', icon: 'none' })
          reject(body)
          return
        }
        if (res.statusCode >= 400 || (body && body.code && body.code !== 0)) {
          uni.showToast({ title: body?.message || '上传失败', icon: 'none' })
          reject(body || { message: '上传失败' })
          return
        }
        resolve(body)
      },
      fail: (err) => {
        uni.showToast({ title: '上传失败', icon: 'none' })
        reject(err)
      },
    })
  })
}
