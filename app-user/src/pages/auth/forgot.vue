<template>
  <view class="page">
    <view class="nav">
      <view class="nav-back" @tap="goBack">‹</view>
      <text class="nav-title">忘记密码</text>
    </view>
    <view class="card">
      <text class="title">忘记密码</text>
      <text class="subtitle">输入注册时的账号和邮箱，我们将发送重置链接</text>

      <view class="field">
        <text class="label">账号</text>
        <input
          v-model="username"
          class="input"
          type="text"
          maxlength="50"
          placeholder="请输入用户名"
          placeholder-class="ph"
        />
      </view>

      <view class="field">
        <text class="label">邮箱</text>
        <input
          v-model="email"
          class="input"
          type="text"
          maxlength="100"
          placeholder="请输入注册邮箱"
          placeholder-class="ph"
        />
      </view>

      <view class="btn" :class="{ disabled: loading }" @tap="onSubmit">
        {{ loading ? '提交中...' : '发送重置邮件' }}
      </view>

      <view v-if="debugUrl" class="debug">
        <text class="debug-title">调试模式：邮件未发出时可用下方链接</text>
        <text class="debug-url" @tap="openUrl">{{ debugUrl }}</text>
        <view class="debug-btn" @tap="openUrl">打开重置网页</view>
      </view>

      <view class="footer">
        <text class="footer-text">想起密码了？</text>
        <text class="link" @tap="goLogin">返回登录</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { api } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'

const username = ref('')
const email = ref('')
const loading = ref(false)
const debugUrl = ref('')

function goBack() {
  safeBack()
}

function goLogin() {
  uni.redirectTo({
    url: '/pages/auth/login',
    fail: () => {
      uni.reLaunch({ url: '/pages/auth/login' })
    },
  })
}

function openUrl() {
  if (!debugUrl.value) return
  // #ifdef H5
  window.open(debugUrl.value, '_blank')
  // #endif
  // #ifndef H5
  uni.setClipboardData({
    data: debugUrl.value,
    success: () => uni.showToast({ title: '链接已复制，请到浏览器打开', icon: 'none' }),
  })
  // #endif
}

async function onSubmit() {
  const u = username.value.trim()
  const e = email.value.trim()
  if (!u) {
    uni.showToast({ title: '请输入账号', icon: 'none' })
    return
  }
  if (!e || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(e)) {
    uni.showToast({ title: '请输入正确邮箱', icon: 'none' })
    return
  }
  if (loading.value) return
  loading.value = true
  debugUrl.value = ''
  try {
    const res = await api.forgotPassword({ username: u, email: e })
    if (res.data && res.data.reset_url) {
      debugUrl.value = res.data.reset_url
    }
    uni.showToast({
      title: res.data && res.data.mailed ? '邮件已发送' : '已生成重置链接',
      icon: 'none',
    })
  } catch (err) {
    // toast handled
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx 40rpx 80rpx;
  box-sizing: border-box;
}
.nav {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 12rpx 0 24rpx;
}
.nav-back {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: #fff;
  text-align: center;
  line-height: 52rpx;
  font-size: 40rpx;
  color: #333;
}
.nav-title {
  font-size: 30rpx;
  font-weight: 600;
  color: #222;
}
.card {
  background: #fff;
  border-radius: 16rpx;
  padding: 48rpx 40rpx;
}
.title {
  font-size: 40rpx;
  font-weight: 700;
  color: #222;
  display: block;
}
.subtitle {
  font-size: 26rpx;
  color: #999;
  margin-top: 12rpx;
  margin-bottom: 40rpx;
  display: block;
  line-height: 1.5;
}
.field {
  margin-bottom: 28rpx;
}
.label {
  display: block;
  font-size: 26rpx;
  color: #666;
  margin-bottom: 12rpx;
}
.input {
  width: 100%;
  height: 88rpx;
  line-height: 88rpx;
  background: #f7f7f7;
  border: 1rpx solid #e8e8e8;
  border-radius: 12rpx;
  padding: 0 24rpx;
  font-size: 30rpx;
  color: #222;
  box-sizing: border-box;
}
.ph {
  color: #bbb;
}
.btn {
  background: #e1251b;
  color: #fff;
  text-align: center;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 44rpx;
  margin-top: 16rpx;
  font-size: 30rpx;
  font-weight: 600;
}
.btn.disabled {
  opacity: 0.6;
}
.debug {
  margin-top: 28rpx;
  padding: 20rpx;
  background: #fff8f0;
  border-radius: 12rpx;
  border: 1rpx solid #ffe0b2;
}
.debug-title {
  display: block;
  font-size: 24rpx;
  color: #c45c00;
  margin-bottom: 12rpx;
}
.debug-url {
  display: block;
  font-size: 22rpx;
  color: #666;
  word-break: break-all;
  line-height: 1.5;
}
.debug-btn {
  margin-top: 16rpx;
  text-align: center;
  height: 64rpx;
  line-height: 64rpx;
  border-radius: 32rpx;
  border: 1rpx solid #e1251b;
  color: #e1251b;
  font-size: 26rpx;
}
.footer {
  display: flex;
  justify-content: center;
  align-items: center;
  margin-top: 36rpx;
}
.footer-text {
  font-size: 26rpx;
  color: #999;
}
.link {
  font-size: 26rpx;
  color: #e1251b;
  margin-left: 8rpx;
}
</style>
