<template>
  <view class="page">
    <view class="nav">
      <view class="nav-back" @tap="goBack">‹</view>
      <text class="nav-title">登录</text>
    </view>
    <view class="card">
      <text class="title">账号登录</text>
      <text class="subtitle">请输入账号和密码</text>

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
        <text class="label">密码</text>
        <view class="pwd-wrap">
          <input
            v-model="password"
            class="input pwd-input"
            :password="!showPwd"
            maxlength="50"
            placeholder="请输入密码"
            placeholder-class="ph"
          />
          <view class="pwd-toggle" @tap="showPwd = !showPwd">
            <!-- 睁眼 / 闭眼 -->
            <view v-if="showPwd" class="eye open">
              <view class="eye-outer" />
              <view class="eye-pupil" />
            </view>
            <view v-else class="eye closed">
              <view class="eye-outer" />
              <view class="eye-slash" />
            </view>
          </view>
        </view>
      </view>

      <view class="remember" @tap="remember = !remember">
        <view class="checkbox" :class="{ checked: remember }">
          <text v-if="remember" class="check">✓</text>
        </view>
        <text class="remember-text">记住密码</text>
        <text class="forgot" @tap.stop="goForgot">忘记密码？</text>
      </view>

      <view class="btn" :class="{ disabled: loading }" @tap="onLogin">
        {{ loading ? '登录中...' : '登录' }}
      </view>

      <view class="footer">
        <text class="footer-text">还没有账号？</text>
        <text class="link" @tap="goRegister">立即注册</text>
      </view>

      <text class="hint">演示账号：user01 / 123456</text>
    </view>
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { api, setAuth } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'

const REMEMBER_KEY = 'login_remember'

const username = ref('')
const password = ref('')
const showPwd = ref(false)
const remember = ref(false)
const loading = ref(false)

function goBack() {
  safeBack()
}

onMounted(() => {
  const saved = uni.getStorageSync(REMEMBER_KEY)
  if (saved && saved.username) {
    username.value = saved.username
    password.value = saved.password || ''
    remember.value = true
  }
})

function saveRemember(u, p) {
  if (remember.value) {
    uni.setStorageSync(REMEMBER_KEY, { username: u, password: p })
  } else {
    uni.removeStorageSync(REMEMBER_KEY)
  }
}

function goRegister() {
  uni.navigateTo({ url: '/pages/auth/register' })
}

function goForgot() {
  uni.navigateTo({ url: '/pages/auth/forgot' })
}

async function onLogin() {
  const u = username.value.trim()
  const p = password.value
  if (!u) {
    uni.showToast({ title: '请输入账号', icon: 'none' })
    return
  }
  if (!p) {
    uni.showToast({ title: '请输入密码', icon: 'none' })
    return
  }
  if (loading.value) return
  loading.value = true
  try {
    const res = await api.login({ username: u, password: p })
    saveRemember(u, p)
    setAuth(res.data.access_token, res.data.user)
    uni.showToast({ title: '登录成功', icon: 'success' })
    setTimeout(() => {
      const pages = getCurrentPages()
      if (pages.length > 1) {
        uni.navigateBack({
          fail: () => uni.reLaunch({ url: '/pages/index/index' }),
        })
      } else {
        uni.reLaunch({ url: '/pages/index/index' })
      }
    }, 400)
  } catch (e) {
    // toast 已在 request 中处理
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
.pwd-wrap {
  position: relative;
  display: flex;
  align-items: center;
}
.pwd-input {
  padding-right: 88rpx;
}
.pwd-toggle {
  position: absolute;
  right: 8rpx;
  top: 0;
  width: 72rpx;
  height: 88rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2;
}
.eye {
  position: relative;
  width: 40rpx;
  height: 28rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.eye-outer {
  width: 36rpx;
  height: 22rpx;
  border: 3rpx solid #999;
  border-radius: 50%;
  box-sizing: border-box;
}
.eye-pupil {
  position: absolute;
  width: 12rpx;
  height: 12rpx;
  border-radius: 50%;
  background: #666;
}
.eye.closed .eye-outer {
  border-color: #bbb;
}
.eye-slash {
  position: absolute;
  width: 40rpx;
  height: 3rpx;
  background: #999;
  transform: rotate(-35deg);
  border-radius: 2rpx;
}
.ph {
  color: #bbb;
}
.remember {
  display: flex;
  align-items: center;
  margin-bottom: 8rpx;
  padding: 4rpx 0;
}
.checkbox {
  width: 36rpx;
  height: 36rpx;
  border: 2rpx solid #ccc;
  border-radius: 6rpx;
  margin-right: 12rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
}
.checkbox.checked {
  background: #e1251b;
  border-color: #e1251b;
}
.check {
  color: #fff;
  font-size: 22rpx;
  line-height: 1;
}
.remember-text {
  font-size: 26rpx;
  color: #666;
  flex: 1;
}
.forgot {
  font-size: 26rpx;
  color: #e1251b;
  margin-left: auto;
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
.hint {
  display: block;
  margin-top: 28rpx;
  text-align: center;
  color: #bbb;
  font-size: 22rpx;
}
</style>
