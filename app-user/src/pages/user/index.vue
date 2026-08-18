<template>
  <view class="page">
    <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
      <view class="nav-inner">
        <text class="nav-title">个人中心</text>
        <view class="cs-entry" @tap="goCs">客服</view>
      </view>
    </view>
    <view class="body" :style="{ paddingTop: navPad + 'px' }">
    <!-- 用户卡片 -->
    <view class="profile-card" @tap="onCardTap">
      <template v-if="user">
        <view class="row">
          <view class="avatar" :style="avatarStyle(user.avatar)">
            <text class="avatar-letter">{{ avatarLetter(user) }}</text>
          </view>
          <view class="info">
            <text class="name">{{ user.nickname || user.username }}</text>
            <view class="uid-row" @tap.stop="copyUid">
              <text class="uid">账号 {{ user.username }}</text>
              <text class="copy">复制</text>
            </view>
            <view class="badges">
              <view class="badge">
                <text class="badge-text">已加入{{ joinedDays }}天</text>
              </view>
            </view>
          </view>
          <view class="edit-btn" @tap.stop="goEdit">编辑</view>
        </view>
      </template>
      <template v-else>
        <view class="row">
          <view class="avatar guest">
            <text class="avatar-letter">?</text>
          </view>
          <view class="info">
            <text class="name">未登录</text>
            <text class="uid">登录后享受完整服务</text>
          </view>
        </view>
        <view class="actions">
          <view class="btn" @tap.stop="goLogin">登录</view>
          <view class="btn ghost" @tap.stop="goRegister">注册</view>
        </view>
      </template>
    </view>

    <!-- 地址快捷入口 -->
    <view v-if="user" class="addr-card" @tap="goAddress">
      <view class="addr-icon">址</view>
      <view class="addr-body">
        <text class="addr-title">{{ defaultAddr ? '收货地址' : '添加收货地址' }}</text>
        <text class="addr-sub">
          {{
            defaultAddr
              ? `${defaultAddr.receiver_name} ${maskPhone(defaultAddr.phone)} · ${defaultAddr.region}${defaultAddr.detail}`
              : '预先填写，下单更快捷'
          }}
        </text>
      </view>
      <text class="addr-action">{{ defaultAddr ? '管理' : '+ 去添加' }}</text>
    </view>

    <view class="menu">
      <view class="menu-item" @tap="go('/pages/order/list')">我的订单</view>
      <view class="menu-item" @tap="go('/pages/refund/list')">退款列表</view>
      <view class="menu-item" @tap="go('/pages/cart/index')">购物车</view>
      <view v-if="user" class="menu-item" @tap="go('/pages/user/coupons')">我的券包</view>
      <view v-if="user" class="menu-item" @tap="goAddress">收货地址</view>
      <view v-if="user" class="menu-item danger" @tap="logout">退出登录</view>
    </view>
    </view>
    <TabBar current="user" />
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, getToken, getUser, clearAuth, setAuth } from '../../utils/request.js'
import { avatarStyle, avatarLetter, maskPhone } from '../../utils/user.js'

const user = ref(null)
const defaultAddr = ref(null)
const joinedDays = ref(0)
const statusBarHeight = ref(0)
const navPad = ref(56)

try {
  const info = uni.getSystemInfoSync()
  statusBarHeight.value = info.statusBarHeight || 0
  navPad.value = statusBarHeight.value + 56
} catch (e) {
  statusBarHeight.value = 0
  navPad.value = 56
}

async function refresh() {
  user.value = getUser()
  defaultAddr.value = null
  joinedDays.value = 0
  if (!getToken()) {
    user.value = null
    return
  }
  try {
    const res = await api.me()
    user.value = res.data
    setAuth(getToken(), res.data)
    if (res.data.created_at) {
      const created = new Date(res.data.created_at)
      const days = Math.max(0, Math.floor((Date.now() - created.getTime()) / 86400000))
      joinedDays.value = days
    }
  } catch (e) {
    user.value = null
    return
  }
  try {
    const list = await api.addressList()
    const rows = list.data || []
    defaultAddr.value = rows.find((a) => a.is_default) || rows[0] || null
  } catch (e) {
    defaultAddr.value = null
  }
}

function goCs() {
  if (!getToken()) {
    goLogin()
    return
  }
  uni.navigateTo({ url: '/pages/cs/chat' })
}

function onCardTap() {
  if (!user.value) {
    goLogin()
    return
  }
  uni.navigateTo({ url: '/pages/user/profile' })
}

function goEdit() {
  uni.navigateTo({ url: '/pages/user/edit' })
}

function goAddress() {
  if (!getToken()) {
    goLogin()
    return
  }
  uni.navigateTo({ url: '/pages/address/list' })
}

function goLogin() {
  uni.navigateTo({ url: '/pages/auth/login' })
}

function goRegister() {
  uni.navigateTo({ url: '/pages/auth/register' })
}

function go(url) {
  if (!getToken()) {
    goLogin()
    return
  }
  uni.navigateTo({ url })
}

function copyUid() {
  if (!user.value) return
  uni.setClipboardData({
    data: user.value.username,
    success: () => uni.showToast({ title: '已复制账号', icon: 'none' }),
  })
}

function logout() {
  clearAuth()
  user.value = null
  defaultAddr.value = null
  uni.showToast({ title: '已退出', icon: 'none' })
}

onShow(refresh)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  box-sizing: border-box;
}
.nav {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  background: #fff;
  z-index: 20;
  border-bottom: 1rpx solid #f0f0f0;
}
.nav-inner {
  height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 28rpx;
}
.nav-title {
  font-size: 34rpx;
  font-weight: 700;
  color: #222;
}
.cs-entry {
  font-size: 28rpx;
  color: #e1251b;
  font-weight: 600;
  padding: 8rpx 8rpx 8rpx 24rpx;
}
.body {
  padding: 24rpx;
  padding-bottom: 140rpx;
  box-sizing: border-box;
}
.profile-card {
  background: #fff;
  border-radius: 20rpx;
  padding: 32rpx;
  margin-bottom: 20rpx;
}
.row {
  display: flex;
  align-items: flex-start;
}
.avatar {
  width: 112rpx;
  height: 112rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.avatar.guest {
  background: #ddd;
}
.avatar-letter {
  color: #fff;
  font-size: 44rpx;
  font-weight: 700;
}
.info {
  flex: 1;
  margin-left: 24rpx;
  min-width: 0;
}
.name {
  font-size: 36rpx;
  font-weight: 700;
  color: #222;
  display: block;
}
.uid-row {
  display: flex;
  align-items: center;
  margin-top: 8rpx;
}
.uid {
  font-size: 24rpx;
  color: #999;
}
.copy {
  margin-left: 12rpx;
  font-size: 22rpx;
  color: #666;
  background: #f3f3f3;
  padding: 2rpx 12rpx;
  border-radius: 8rpx;
}
.badges {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 16rpx;
}
.badge {
  border: 1rpx solid #e8e8e8;
  border-radius: 24rpx;
  padding: 6rpx 16rpx;
  background: #fafafa;
}
.badge-text {
  font-size: 22rpx;
  color: #666;
}
.edit-btn {
  flex-shrink: 0;
  border: 1rpx solid #ddd;
  border-radius: 28rpx;
  padding: 8rpx 24rpx;
  font-size: 24rpx;
  color: #333;
  margin-top: 8rpx;
}
.actions {
  display: flex;
  gap: 20rpx;
  margin-top: 28rpx;
}
.btn {
  background: #e1251b;
  color: #fff;
  padding: 14rpx 40rpx;
  border-radius: 28rpx;
  font-size: 28rpx;
}
.btn.ghost {
  background: #fff;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
.addr-card {
  background: #fff;
  border-radius: 20rpx;
  padding: 28rpx;
  margin-bottom: 20rpx;
  display: flex;
  align-items: center;
}
.addr-icon {
  width: 72rpx;
  height: 72rpx;
  border-radius: 16rpx;
  background: #fff0ee;
  color: #e1251b;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
  font-weight: 700;
  flex-shrink: 0;
}
.addr-body {
  flex: 1;
  margin: 0 20rpx;
  min-width: 0;
}
.addr-title {
  font-size: 28rpx;
  color: #222;
  font-weight: 600;
  display: block;
}
.addr-sub {
  font-size: 22rpx;
  color: #999;
  margin-top: 8rpx;
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.addr-action {
  flex-shrink: 0;
  border: 1rpx solid #ddd;
  border-radius: 28rpx;
  padding: 10rpx 20rpx;
  font-size: 24rpx;
  color: #333;
}
.menu {
  background: #fff;
  border-radius: 20rpx;
  overflow: hidden;
}
.menu-item {
  padding: 32rpx 28rpx;
  border-bottom: 1rpx solid #f0f0f0;
  font-size: 28rpx;
  color: #333;
}
.menu-item.danger {
  color: #e1251b;
}
</style>
