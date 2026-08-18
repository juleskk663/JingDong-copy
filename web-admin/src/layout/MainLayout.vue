<template>
  <el-container class="layout-container">
    <el-aside width="200px" class="sidebar">
      <div class="logo">
        <h2>管理员后台</h2>
      </div>
      <el-menu
        :default-active="currentRoute"
        router
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409eff"
      >
        <el-menu-item index="/dashboard" v-if="hasPermission(['cs', 'biz_admin', 'tech_admin'])">
          <el-icon><DataLine /></el-icon>
          <span>数据看板</span>
        </el-menu-item>
        <el-menu-item index="/users" v-if="hasPermission(['cs', 'biz_admin', 'tech_admin'])">
          <el-icon><User /></el-icon>
          <span>用户管理</span>
        </el-menu-item>
        <el-menu-item index="/refunds" v-if="hasPermission(['cs', 'biz_admin', 'tech_admin'])">
          <el-icon><Ticket /></el-icon>
          <span>退款仲裁</span>
        </el-menu-item>
        <el-menu-item index="/cs" v-if="hasPermission(['cs', 'biz_admin', 'tech_admin'])">
          <el-icon><ChatDotRound /></el-icon>
          <span>客服消息</span>
        </el-menu-item>
        <el-menu-item index="/merchants" v-if="hasPermission(['biz_admin', 'tech_admin'])">
          <el-icon><Shop /></el-icon>
          <span>商家管理</span>
        </el-menu-item>
        <el-menu-item index="/orders" v-if="hasPermission(['biz_admin', 'tech_admin'])">
          <el-icon><ShoppingCart /></el-icon>
          <span>订单管理</span>
        </el-menu-item>
        <el-menu-item index="/activities" v-if="hasPermission(['biz_admin', 'tech_admin'])">
          <el-icon><Present /></el-icon>
          <span>活动管理</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <div class="header-left">
          <h3>{{ pageTitle }}</h3>
        </div>
        <div class="header-right">
          <el-dropdown @command="handleCommand">
            <span class="user-info">
              <el-icon><UserFilled /></el-icon>
              {{ userName }} ({{ roleText }})
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout">退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="main-content">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'

const router = useRouter()
const route = useRoute()

const user = JSON.parse(localStorage.getItem('admin_user') || 'null')

const currentRoute = computed(() => route.path)
const pageTitle = computed(() => route.meta.title || '管理员后台')
const userName = computed(() => user?.username || '管理员')

const roleMap = {
  cs: '普通客服',
  biz_admin: '业务管理员',
  tech_admin: '技术管理员',
}
const roleText = computed(() => roleMap[user?.role] || user?.role)

// 权限检查
const hasPermission = (roles) => {
  if (!user || !user.role) return false
  return roles.includes(user.role)
}

const handleCommand = (command) => {
  if (command === 'logout') {
    localStorage.removeItem('admin_token')
    localStorage.removeItem('admin_user')
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}
</script>

<style scoped>
.layout-container {
  height: 100vh;
}

.sidebar {
  background: #304156;
  overflow-y: auto;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  border-bottom: 1px solid #434a53;
}

.logo h2 {
  font-size: 18px;
  margin: 0;
}

.header {
  background: #fff;
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 24px;
}

.header-left h3 {
  margin: 0;
  font-size: 18px;
  color: #333;
}

.user-info {
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
}

.main-content {
  background: #f0f2f5;
  padding: 24px;
  overflow-y: auto;
}
</style>
