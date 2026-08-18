import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    component: () => import('../views/LoginView.vue'),
    meta: { public: true, title: '商家登录' },
  },
  {
    path: '/',
    component: () => import('../layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', component: () => import('../views/DashboardView.vue'), meta: { title: '店铺概览' } },
      { path: 'products', component: () => import('../views/ProductsView.vue'), meta: { title: '商品管理' } },
      { path: 'orders', component: () => import('../views/OrdersView.vue'), meta: { title: '订单管理' } },
      { path: 'refunds', component: () => import('../views/RefundsView.vue'), meta: { title: '退款审核' } },
      { path: 'activities', component: () => import('../views/ActivitiesView.vue'), meta: { title: '活动管理' } },
      { path: 'chats', component: () => import('../views/ChatView.vue'), meta: { title: '客服消息' } },
    ],
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to) => {
  const token = localStorage.getItem('merchant_token')
  if (!to.meta.public && !token) return '/login'
  if (to.path === '/login' && token) return '/'
  document.title = to.meta.title ? `${to.meta.title} · 商家后台` : '商家后台'
  return true
})

export default router
