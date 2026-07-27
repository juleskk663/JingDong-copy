<template>
  <view class="page">
    <view class="card profile">
      <template v-if="user">
        <text class="name">{{ user.nickname || user.username }}</text>
        <text class="sub">@{{ user.username }} · {{ user.role }}</text>
      </template>
      <template v-else>
        <text class="name">未登录</text>
        <view class="btn" @tap="goLogin">去登录</view>
      </template>
    </view>
    <view class="menu">
      <view class="menu-item" @tap="go('/pages/order/list')">我的订单</view>
      <view class="menu-item" @tap="go('/pages/refund/list')">退款列表</view>
      <view class="menu-item" @tap="go('/pages/cart/index')">购物车</view>
      <view v-if="user" class="menu-item danger" @tap="logout">退出登录</view>
    </view>
    <TabBar current="user" />
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, getToken, getUser, clearAuth, setAuth } from '../../utils/request.js'

const user = ref(null)

async function refresh() {
  user.value = getUser()
  if (!getToken()) {
    user.value = null
    return
  }
  try {
    const res = await api.me()
    user.value = res.data
    setAuth(getToken(), res.data)
  } catch (e) {
    user.value = null
  }
}

function goLogin() {
  uni.navigateTo({ url: '/pages/auth/login' })
}

function go(url) {
  if (!getToken()) {
    goLogin()
    return
  }
  uni.navigateTo({ url })
}

function logout() {
  clearAuth()
  user.value = null
  uni.showToast({ title: '已退出', icon: 'none' })
}

onShow(refresh)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
  padding-bottom: 140rpx;
}
.card {
  background: #fff;
  border-radius: 16rpx;
  padding: 32rpx;
  margin-bottom: 24rpx;
}
.name {
  font-size: 36rpx;
  font-weight: 700;
  display: block;
}
.sub {
  color: #999;
  font-size: 24rpx;
  margin-top: 8rpx;
  display: block;
}
.btn {
  margin-top: 20rpx;
  background: #e1251b;
  color: #fff;
  display: inline-block;
  padding: 12rpx 32rpx;
  border-radius: 28rpx;
}
.menu {
  background: #fff;
  border-radius: 16rpx;
  overflow: hidden;
}
.menu-item {
  padding: 32rpx 28rpx;
  border-bottom: 1rpx solid #f0f0f0;
  font-size: 28rpx;
}
.menu-item.danger {
  color: #e1251b;
}
</style>
