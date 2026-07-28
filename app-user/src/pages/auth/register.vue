<template>
  <view class="page">
    <view class="nav">
      <view class="nav-back" @tap="goBack">‹</view>
      <text class="nav-title">注册</text>
    </view>
    <view class="card">
      <text class="title">注册账号</text>
      <text class="subtitle">创建账号后即可下单购物</text>

      <view class="field">
        <text class="label">账号</text>
        <input
          v-model="username"
          class="input"
          type="text"
          maxlength="50"
          placeholder="至少 3 个字符"
          placeholder-class="ph"
        />
      </view>

      <view class="field">
        <text class="label">昵称（选填）</text>
        <input
          v-model="nickname"
          class="input"
          type="text"
          maxlength="50"
          placeholder="不填则使用账号名"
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
          placeholder="请输入邮箱"
          placeholder-class="ph"
        />
      </view>

      <view class="field">
        <text class="label">性别</text>
        <view class="gender-row">
          <view
            v-for="g in genderOptions"
            :key="g.value"
            class="gender-chip"
            :class="{ active: gender === g.value }"
            @tap="gender = g.value"
          >
            {{ g.label }}
          </view>
        </view>
      </view>

      <view class="field">
        <text class="label">密码</text>
        <input
          v-model="password"
          class="input"
          type="password"
          password
          maxlength="50"
          placeholder="请设置密码"
          placeholder-class="ph"
        />
        <view class="rules">
          <view class="rule" :class="{ ok: ruleLen }">
            <text class="dot">●</text>
            <text>长度至少 6 位</text>
          </view>
          <view class="rule" :class="{ ok: ruleCase }">
            <text class="dot">●</text>
            <text>同时包含大写和小写字母</text>
          </view>
          <view class="rule" :class="{ ok: ruleKinds }">
            <text class="dot">●</text>
            <text>数字、英文字母、简单符号至少两种</text>
          </view>
        </view>
      </view>

      <view class="field">
        <text class="label">确认密码</text>
        <input
          v-model="confirmPassword"
          class="input"
          type="password"
          password
          maxlength="50"
          placeholder="再次输入密码"
          placeholder-class="ph"
        />
      </view>

      <view class="field">
        <text class="label">验证码</text>
        <view class="captcha-row">
          <input
            v-model="captchaInput"
            class="input captcha-input"
            type="text"
            maxlength="4"
            placeholder="请输入验证码"
            placeholder-class="ph"
          />
          <view class="captcha-box" @tap="refreshCaptcha">
            <text
              v-for="(ch, i) in captchaChars"
              :key="i"
              class="captcha-char"
              :style="captchaCharStyle(i)"
            >{{ ch }}</text>
          </view>
        </view>
        <text class="captcha-tip">点击验证码可刷新</text>
      </view>

      <view class="btn" :class="{ disabled: loading }" @tap="onRegister">
        {{ loading ? '注册中...' : '注册' }}
      </view>

      <view class="footer">
        <text class="footer-text">已有账号？</text>
        <text class="link" @tap="goLogin">去登录</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api, setAuth } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'

const genderOptions = [
  { value: 'male', label: '男' },
  { value: 'female', label: '女' },
  { value: 'secret', label: '保密' },
]

const username = ref('')
const nickname = ref('')
const email = ref('')
const gender = ref('')
const password = ref('')
const confirmPassword = ref('')
const captchaCode = ref('')
const captchaInput = ref('')
const loading = ref(false)

const captchaChars = computed(() => captchaCode.value.split(''))

const ruleLen = computed(() => password.value.length >= 6)
const ruleCase = computed(() => /[A-Z]/.test(password.value) && /[a-z]/.test(password.value))
const ruleKinds = computed(() => {
  const p = password.value
  let kinds = 0
  if (/[0-9]/.test(p)) kinds += 1
  if (/[A-Za-z]/.test(p)) kinds += 1
  if (/[!@#$%^&*()_+\-=[\]{};':"\\|,.<>/?`~]/.test(p)) kinds += 1
  return kinds >= 2
})

const CHARSET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'

function refreshCaptcha() {
  let code = ''
  for (let i = 0; i < 4; i++) {
    code += CHARSET[Math.floor(Math.random() * CHARSET.length)]
  }
  captchaCode.value = code
  captchaInput.value = ''
}

function captchaCharStyle(i) {
  const colors = ['#e1251b', '#2d6cdf', '#1a9b5c', '#c45c00']
  const rotates = [-12, 8, -6, 10]
  return {
    color: colors[i % colors.length],
    transform: `rotate(${rotates[i % rotates.length]}deg)`,
  }
}

onMounted(refreshCaptcha)

function goBack() {
  safeBack()
}

function goLogin() {
  uni.redirectTo({
    url: '/pages/auth/login',
    fail: () => uni.reLaunch({ url: '/pages/auth/login' }),
  })
}

function isEmail(v) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)
}

async function onRegister() {
  const u = username.value.trim()
  const p = password.value
  const n = nickname.value.trim()
  const e = email.value.trim()
  if (u.length < 3) {
    uni.showToast({ title: '账号至少 3 个字符', icon: 'none' })
    return
  }
  if (!e || !isEmail(e)) {
    uni.showToast({ title: '请填写正确邮箱', icon: 'none' })
    return
  }
  if (!gender.value) {
    uni.showToast({ title: '请选择性别', icon: 'none' })
    return
  }
  if (!ruleLen.value || !ruleCase.value || !ruleKinds.value) {
    uni.showToast({ title: '密码未满足全部要求', icon: 'none' })
    return
  }
  if (p !== confirmPassword.value) {
    uni.showToast({ title: '两次密码不一致', icon: 'none' })
    return
  }
  if (captchaInput.value.trim().toUpperCase() !== captchaCode.value) {
    uni.showToast({ title: '验证码错误', icon: 'none' })
    refreshCaptcha()
    return
  }
  if (loading.value) return
  loading.value = true
  try {
    const res = await api.register({
      username: u,
      password: p,
      nickname: n || u,
      email: e,
      gender: gender.value,
    })
    setAuth(res.data.access_token, res.data.user)
    uni.showToast({ title: '注册成功', icon: 'success' })
    setTimeout(() => uni.reLaunch({ url: '/pages/index/index' }), 400)
  } catch (err) {
    refreshCaptcha()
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
.ph {
  color: #bbb;
}
.gender-row {
  display: flex;
  gap: 16rpx;
}
.gender-chip {
  flex: 1;
  text-align: center;
  height: 72rpx;
  line-height: 72rpx;
  border-radius: 12rpx;
  background: #f7f7f7;
  border: 1rpx solid #e8e8e8;
  font-size: 28rpx;
  color: #666;
}
.gender-chip.active {
  color: #e1251b;
  border-color: #e1251b;
  background: #fff5f4;
  font-weight: 600;
}
.rules {
  margin-top: 16rpx;
  padding: 8rpx 4rpx 0;
}
.rule {
  display: flex;
  align-items: center;
  gap: 10rpx;
  font-size: 24rpx;
  color: #bbb;
  margin-bottom: 8rpx;
  transition: color 0.2s;
}
.rule .dot {
  font-size: 18rpx;
}
.rule.ok {
  color: #1a9b5c;
  font-weight: 500;
}
.captcha-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.captcha-input {
  flex: 1;
}
.captcha-box {
  width: 200rpx;
  height: 88rpx;
  border-radius: 12rpx;
  background: linear-gradient(135deg, #f0f4ff 0%, #fff5f0 50%, #f5fff8 100%);
  border: 1rpx solid #e0e0e0;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4rpx;
  flex-shrink: 0;
  letter-spacing: 2rpx;
  user-select: none;
}
.captcha-char {
  font-size: 36rpx;
  font-weight: 700;
  font-style: italic;
}
.captcha-tip {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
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
