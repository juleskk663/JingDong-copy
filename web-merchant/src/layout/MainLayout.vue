<template>
  <el-container class="layout">
    <el-aside width="220px" class="aside">
      <div class="brand">商家后台</div>
      <el-menu :default-active="$route.path" router background-color="#001529" text-color="#a6adb4"
        active-text-color="#ffffff">
        <el-menu-item index="/dashboard">
          <el-icon><DataBoard /></el-icon><span>店铺概览</span>
        </el-menu-item>
        <el-menu-item index="/products">
          <el-icon><Goods /></el-icon><span>商品管理</span>
        </el-menu-item>
        <el-menu-item index="/orders">
          <el-icon><Tickets /></el-icon><span>订单管理</span>
        </el-menu-item>
        <el-menu-item index="/refunds">
          <el-icon><RefreshLeft /></el-icon><span>退款审核</span>
        </el-menu-item>
        <el-menu-item index="/activities">
          <el-icon><Present /></el-icon><span>活动管理</span>
        </el-menu-item>
        <el-menu-item index="/chats">
          <el-icon><ChatDotRound /></el-icon><span>客服消息</span>
        </el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="header">
        <span class="page-title">{{ $route.meta.title }}</span>
        <div class="right">
          <span class="shop">{{ user.nickname || user.username }}</span>
          <el-button text type="danger" @click="logout">退出登录</el-button>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { DataBoard, Goods, Tickets, RefreshLeft, ChatDotRound, Present } from '@element-plus/icons-vue'
import { clearAuth, getUser } from '../api'

const router = useRouter()
const user = getUser()

async function logout() {
  await ElMessageBox.confirm('确定退出登录吗？', '提示', { type: 'warning' })
  clearAuth()
  router.push('/login')
}
</script>

<style scoped>
.layout { height: 100vh; }
.aside { background: #001529; }
.brand {
  height: 60px; line-height: 60px; text-align: center;
  color: #fff; font-size: 18px; font-weight: 600; letter-spacing: 2px;
}
.aside :deep(.el-menu) { border-right: none; }
.header {
  display: flex; align-items: center; justify-content: space-between;
  background: #fff; border-bottom: 1px solid #e4e7ed;
}
.page-title { font-size: 16px; font-weight: 600; }
.right { display: flex; align-items: center; gap: 12px; }
.shop { color: #606266; }
.main { background: #f0f2f5; }
</style>
