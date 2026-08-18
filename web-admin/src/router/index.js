import { createRouter, createWebHistory } from 'vue-router'
import { ElMessage } from 'element-plus'
import MainLayout from '../layout/MainLayout.vue'
import LoginView from '../views/LoginView.vue'
import DashboardView from '../views/DashboardView.vue'
import UsersView from '../views/UsersView.vue'
import RefundsView from '../views/RefundsView.vue'
import MerchantsView from '../views/MerchantsView.vue'
import OrdersView from '../views/OrdersView.vue'
import ChatView from '../views/ChatView.vue'
import ActivitiesView from '../views/ActivitiesView.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: LoginView,
    meta: { hideLayout: true },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: DashboardView,
        meta: { title: '数据看板', roles: ['cs', 'biz_admin', 'tech_admin'] },
      },
      {
        path: 'users',
        name: 'Users',
        component: UsersView,
        meta: { title: '用户管理', roles: ['cs', 'biz_admin', 'tech_admin'] },
      },
      {
        path: 'refunds',
        name: 'Refunds',
        component: RefundsView,
        meta: { title: '退款仲裁', roles: ['cs', 'biz_admin', 'tech_admin'] },
      },
      {
        path: 'cs',
        name: 'CsChat',
        component: ChatView,
        meta: { title: '客服消息', roles: ['cs', 'biz_admin', 'tech_admin'] },
      },
      {
        path: 'merchants',
        name: 'Merchants',
        component: MerchantsView,
        meta: { title: '商家管理', roles: ['biz_admin', 'tech_admin'] },
      },
      {
        path: 'orders',
        name: 'Orders',
        component: OrdersView,
        meta: { title: '订单管理', roles: ['biz_admin', 'tech_admin'] },
      },
      {
        path: 'activities',
        name: 'Activities',
        component: ActivitiesView,
        meta: { title: '活动管理', roles: ['biz_admin', 'tech_admin'] },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = localStorage.getItem('admin_token')
  const user = JSON.parse(localStorage.getItem('admin_user') || 'null')

  if (to.path !== '/login' && !token) {
    next('/login')
  } else if (to.path === '/login' && token) {
    next('/')
  } else if (to.meta.roles && user) {
    // 检查角色权限
    if (to.meta.roles.includes(user.role)) {
      next()
    } else {
      ElMessage.error('权限不足')
      next(from.path)
    }
  } else {
    next()
  }
})

export default router
