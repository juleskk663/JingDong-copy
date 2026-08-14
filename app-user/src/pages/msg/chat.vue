<template>
  <view class="page">
    <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
      <view class="nav-inner">
        <view class="nav-back" @tap="goBack">‹</view>
        <view class="nav-mid">
          <text class="nav-title">{{ shopName || '店铺客服' }}</text>
          <text class="nav-sub">咨询记录会一直保留</text>
        </view>
        <text class="nav-link" @tap="goShop">进店</text>
      </view>
    </view>

    <scroll-view
      class="msgs"
      scroll-y
      :scroll-into-view="bottomId"
      :style="{ paddingTop: navPad + 'px', paddingBottom: composerPad }"
    >
      <view
        v-for="m in messages"
        :key="m.id"
        class="row"
        :class="m.sender_role"
      >
        <view v-if="m.sender_role !== 'user'" class="avatar">店</view>
        <view class="bubble" :class="{ welcome: isWelcome(m) }">
          <text class="bubble-text">{{ m.content }}</text>
          <view v-if="isWelcome(m) && faqs.length" class="faq-list">
            <text
              v-for="f in faqs"
              :key="f.q"
              class="faq"
              @tap="sendFaq(f.q)"
            >{{ f.q }}</text>
          </view>
          <text class="time">{{ formatTime(m.created_at) }}</text>
        </view>
      </view>
      <view id="msg-bottom" class="anchor" />
    </scroll-view>

    <view class="composer">
      <scroll-view class="chips" scroll-x>
        <view class="chip" v-for="f in faqs" :key="'c' + f.q" @tap="sendFaq(f.q)">{{ f.q }}</view>
      </scroll-view>
      <view class="composer-row">
        <input
          v-model="draft"
          class="input"
          confirm-type="send"
          maxlength="1000"
          placeholder="请输入您要咨询的内容..."
          placeholder-class="ph"
          :disabled="sending"
          @confirm="send"
        />
        <view class="send" :class="{ disabled: sending || !draft.trim() }" @tap="send">发送</view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { nextTick, ref } from 'vue'
import { onHide, onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'
import { subscribeRealtime } from '../../utils/realtime.js'
import { safeBack } from '../../utils/nav.js'

const statusBarHeight = ref(0)
const navPad = ref(88)
const composerPad = ref('180rpx')
const shopName = ref('')
const merchantId = ref(0)
const sessionId = ref(null)
const messages = ref([])
const faqs = ref([])
const draft = ref('')
const sending = ref(false)
const bottomId = ref('')
let timer = null
let stopRealtime = null
let lastStamp = ''

function goBack() {
  safeBack('/pages/msg/index')
}

function goShop() {
  if (!merchantId.value) return
  uni.navigateTo({ url: `/pages/merchant/shop?id=${merchantId.value}` })
}

function formatTime(v) {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(11, 16)
}

function isWelcome(m) {
  return m.sender_role === 'bot' && (m.content || '').includes('欢迎光临')
}

function stampOf(data) {
  const msgs = (data && data.messages) || []
  const last = msgs.length ? msgs[msgs.length - 1].id : 0
  return `${data?.id || 0}:${msgs.length}:${last}`
}

function applySession(data) {
  const stamp = stampOf(data)
  const changed = stamp !== lastStamp
  lastStamp = stamp
  sessionId.value = data.id
  merchantId.value = data.merchant_id
  shopName.value = data.shop_name || '店铺客服'
  messages.value = data.messages || []
  faqs.value = data.faqs || []
  if (!changed) return
  nextTick(() => {
    bottomId.value = ''
    setTimeout(() => {
      bottomId.value = 'msg-bottom'
    }, 30)
  })
}

async function openChat(mid) {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  const res = await api.inboxOpenChat(mid)
  applySession(res.data)
}

async function refresh() {
  if (!sessionId.value) return
  const res = await api.inboxChat(sessionId.value)
  applySession(res.data)
}

async function send() {
  const text = draft.value.trim()
  if (!text || sending.value || !sessionId.value) return
  sending.value = true
  try {
    const res = await api.inboxSend(sessionId.value, { content: text })
    draft.value = ''
    applySession(res.data)
  } catch (e) {
    // handled
  } finally {
    sending.value = false
  }
}

function sendFaq(q) {
  draft.value = q
  send()
}

onLoad(async (q) => {
  const sys = uni.getSystemInfoSync()
  statusBarHeight.value = sys.statusBarHeight || 0
  navPad.value = (sys.statusBarHeight || 0) + 44
  const mid = Number(q.merchant_id || 0)
  if (!mid) {
    uni.showToast({ title: '缺少店铺信息', icon: 'none' })
    return
  }
  merchantId.value = mid
  try {
    await openChat(mid)
  } catch (e) {
    // handled
  }
})

onShow(() => {
  if (sessionId.value) refresh().catch(() => {})
  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    refresh().catch(() => {})
  }, 8000)
  if (stopRealtime) stopRealtime()
  stopRealtime = subscribeRealtime((ev) => {
    if (ev.type === 'merchant_message') {
      if (!ev.session_id || ev.session_id === sessionId.value) {
        refresh().catch(() => {})
      }
    }
  })
})

onHide(() => {
  if (timer) clearInterval(timer)
  timer = null
  if (stopRealtime) {
    stopRealtime()
    stopRealtime = null
  }
})

onUnload(() => {
  if (timer) clearInterval(timer)
  if (stopRealtime) {
    stopRealtime()
    stopRealtime = null
  }
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f2f2f2;
}
.nav {
  position: fixed;
  left: 0;
  right: 0;
  z-index: 20;
  background: #fff;
}
.nav-inner {
  height: 88rpx;
  display: flex;
  align-items: center;
  padding: 0 20rpx;
}
.nav-back {
  width: 56rpx;
  font-size: 44rpx;
  color: #333;
}
.nav-mid {
  flex: 1;
  text-align: center;
}
.nav-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #222;
}
.nav-sub {
  display: block;
  font-size: 20rpx;
  color: #999;
}
.nav-link {
  font-size: 24rpx;
  color: #e1251b;
}
.msgs {
  height: 100vh;
  box-sizing: border-box;
  padding: 20rpx 20rpx 0;
}
.row {
  display: flex;
  gap: 12rpx;
  margin-bottom: 24rpx;
  align-items: flex-start;
}
.row.user {
  flex-direction: row-reverse;
}
.avatar {
  width: 64rpx;
  height: 64rpx;
  border-radius: 12rpx;
  background: #e1251b;
  color: #fff;
  font-size: 24rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.bubble {
  max-width: 74%;
  background: #fff;
  border-radius: 12rpx;
  padding: 16rpx 20rpx;
}
.row.user .bubble {
  background: #e1251b;
}
.bubble-text {
  font-size: 28rpx;
  color: #333;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
}
.row.user .bubble-text {
  color: #fff;
}
.welcome .bubble-text {
  font-weight: 600;
}
.faq-list {
  margin-top: 16rpx;
  padding-top: 12rpx;
  border-top: 1rpx solid #f0f0f0;
}
.faq {
  display: block;
  padding: 10rpx 0;
  font-size: 26rpx;
  color: #2d8cf0;
}
.time {
  display: block;
  margin-top: 8rpx;
  font-size: 20rpx;
  color: #bbb;
}
.row.user .time {
  color: rgba(255, 255, 255, 0.7);
}
.anchor {
  height: 8rpx;
}
.composer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  background: #fff;
  padding-bottom: env(safe-area-inset-bottom);
  border-top: 1rpx solid #eee;
}
.chips {
  white-space: nowrap;
  padding: 12rpx 16rpx 0;
}
.chip {
  display: inline-block;
  margin-right: 12rpx;
  padding: 8rpx 20rpx;
  border-radius: 28rpx;
  background: #f7f7f7;
  font-size: 22rpx;
  color: #555;
}
.composer-row {
  display: flex;
  gap: 12rpx;
  padding: 12rpx 16rpx 16rpx;
  align-items: center;
}
.input {
  flex: 1;
  height: 72rpx;
  background: #f5f5f5;
  border-radius: 36rpx;
  padding: 0 24rpx;
  font-size: 28rpx;
}
.ph {
  color: #bbb;
}
.send {
  width: 120rpx;
  height: 72rpx;
  line-height: 72rpx;
  text-align: center;
  background: #e1251b;
  color: #fff;
  border-radius: 36rpx;
  font-size: 26rpx;
}
.send.disabled {
  opacity: 0.5;
}
</style>
