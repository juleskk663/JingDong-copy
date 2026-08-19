<template>
  <el-container class="layout">
    <el-aside width="232px" class="aside">
      <div class="signboard">
        <div class="seal">商</div>
        <div class="sign-text">商家后台</div>
      </div>
      <el-menu :default-active="$route.path" router background-color="transparent" text-color="#9ba0a8"
        active-text-color="#ffffff">
        <el-menu-item index="/dashboard">
          <el-icon><DataBoard /></el-icon><span>今日账房</span>
        </el-menu-item>
        <el-menu-item index="/products">
          <el-icon><Goods /></el-icon><span>商品管理</span>
        </el-menu-item>
        <el-menu-item index="/orders">
          <el-icon><Tickets /></el-icon><span>订单发货</span>
        </el-menu-item>
        <el-menu-item index="/refunds">
          <el-icon><RefreshLeft /></el-icon><span>退款审核</span>
        </el-menu-item>
        <el-menu-item index="/activities">
          <el-icon><Present /></el-icon><span>活动报名</span>
        </el-menu-item>
        <el-menu-item index="/chats">
          <el-icon><ChatDotRound /></el-icon><span>客服消息</span>
        </el-menu-item>
      </el-menu>
      <div class="aside-foot">
        <span class="foot-rule"></span>
        <span class="foot-text">JingDong-copy · 账房 v2.0</span>
      </div>
    </el-aside>

    <el-container>
      <el-header class="header">
        <h1 class="page-title">{{ $route.meta.title }}</h1>
        <div class="right">
          <el-dropdown trigger="click" @command="onCommand">
            <div class="user-chip">
              <div class="avatar">{{ avatarLetter }}</div>
              <span class="nickname">{{ user.nickname || user.username }}</span>
              <el-icon class="arrow"><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>
      <el-main class="main">
        <router-view />
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import {
  ArrowDown, ChatDotRound, DataBoard, Goods, Present,
  RefreshLeft, SwitchButton, Tickets,
} from '@element-plus/icons-vue'
import { clearAuth, getUser } from '../api'

const router = useRouter()
const user = getUser()

const avatarLetter = computed(() => {
  const n = user.nickname || user.username || '商'
  return n.slice(0, 1)
})

async function onCommand(cmd) {
  if (cmd !== 'logout') return
  await ElMessageBox.confirm('确定退出登录吗？', '提示', { type: 'warning' })
  clearAuth()
  router.push('/login')
}
</script>

<style scoped>
.layout {
  height: 100vh;
}

/* ---------- 侧栏：墨板招牌 ---------- */

.aside {
  background: var(--ink);
  display: flex;
  flex-direction: column;
}

/* 招牌：印章 + 竖排宋体 */
.signboard {
  display: flex;
  align-items: flex-start;
  justify-content: center;
  gap: 14px;
  padding: 26px 16px 22px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}

.seal {
  width: 38px;
  height: 38px;
  border-radius: 4px;
  background: var(--cinnabar);
  color: #fff;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 21px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 8px rgba(200, 22, 35, 0.4), inset 0 0 0 1px rgba(255, 255, 255, 0.18);
  transform: rotate(-3deg); /* 印章落款的随性 */
  flex-shrink: 0;
}

.sign-text {
  writing-mode: vertical-rl;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 22px;
  letter-spacing: 0.32em;
  color: #f2efe8; /* 米白墨字 */
  line-height: 1;
  padding: 2px 0 0; /* 字距会作用于末字之后，补偿首字视觉居中 */
}

.aside :deep(.el-menu) {
  border-right: none;
  padding: 8px 12px;
  flex: 1;
}

.aside :deep(.el-menu-item) {
  border-radius: 4px;
  margin: 2px 0;
  height: 44px;
  line-height: 44px;
  transition: background 0.16s ease, color 0.16s ease;
}

.aside :deep(.el-menu-item:hover) {
  background: var(--ink-soft);
  color: #f2f3f5;
}

.aside :deep(.el-menu-item.is-active) {
  background: rgba(255, 255, 255, 0.06);
  color: #fff;
  box-shadow: inset 3px 0 0 var(--cinnabar); /* 朱砂左嵌条 */
}

.aside :deep(.el-menu-item .el-icon) {
  margin-right: 10px;
}

.aside-foot {
  padding: 14px 20px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.foot-rule {
  height: 1px;
  background: linear-gradient(90deg, rgba(156, 122, 46, 0.5), transparent); /* 金线收尾 */
}

.foot-text {
  color: #4b4f58;
  font-size: 12px;
  letter-spacing: 0.05em;
}

/* ---------- 顶栏 ---------- */

.header {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid var(--line);
}

.page-title {
  margin: 0;
  font-family: var(--font-display);
  font-weight: 600;
  font-size: 19px;
  color: var(--text);
  display: flex;
  align-items: center;
  gap: 10px;
}

.page-title::before {
  content: '';
  width: 8px;
  height: 8px;
  background: var(--cinnabar); /* 朱砂方点 */
  flex-shrink: 0;
}

.right {
  display: flex;
  align-items: center;
}

.user-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 10px;
  border-radius: 4px;
  cursor: pointer;
  transition: background 0.15s ease;
}

.user-chip:hover {
  background: var(--paper);
}

.avatar {
  width: 34px;
  height: 34px;
  border-radius: 4px; /* 方章，非圆头像 */
  background: var(--ink);
  color: #f2efe8;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 16px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 1px rgba(156, 122, 46, 0.55); /* 描金边 */
}

.nickname {
  font-size: 14px;
  color: var(--text-2);
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.arrow {
  font-size: 12px;
  color: var(--text-3);
}

.main {
  background: var(--paper);
}
</style>
