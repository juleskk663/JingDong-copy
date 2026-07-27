<template>
  <view class="page">
    <view class="card">
      <text class="title">用户登录</text>
      <input v-model="username" class="input" placeholder="用户名 user01" />
      <input v-model="password" class="input" password placeholder="密码 123456" />
      <view class="btn" @tap="onLogin">登录</view>
      <view class="btn ghost" @tap="onRegister">注册并登录</view>
      <text class="hint">演示账号：user01 / 123456</text>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { api, setAuth } from '../../utils/request.js'

const username = ref('user01')
const password = ref('123456')

async function onLogin() {
  const res = await api.login({ username: username.value, password: password.value })
  setAuth(res.data.access_token, res.data.user)
  uni.showToast({ title: '登录成功', icon: 'success' })
  setTimeout(() => uni.reLaunch({ url: '/pages/index/index' }), 400)
}

async function onRegister() {
  const res = await api.register({
    username: username.value,
    password: password.value,
    nickname: username.value,
  })
  setAuth(res.data.access_token, res.data.user)
  uni.showToast({ title: '注册成功', icon: 'success' })
  setTimeout(() => uni.reLaunch({ url: '/pages/index/index' }), 400)
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 80rpx 40rpx;
}
.card {
  background: #fff;
  border-radius: 16rpx;
  padding: 40rpx;
}
.title {
  font-size: 36rpx;
  font-weight: 700;
  margin-bottom: 32rpx;
  display: block;
}
.input {
  background: #f5f5f5;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 20rpx;
  font-size: 28rpx;
}
.btn {
  background: #e1251b;
  color: #fff;
  text-align: center;
  padding: 22rpx;
  border-radius: 40rpx;
  margin-top: 16rpx;
  font-size: 28rpx;
}
.btn.ghost {
  background: #fff;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
.hint {
  display: block;
  margin-top: 24rpx;
  color: #999;
  font-size: 24rpx;
}
</style>
