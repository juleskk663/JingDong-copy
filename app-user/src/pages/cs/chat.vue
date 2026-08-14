<template>
  <view class="page">
    <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
      <view class="nav-inner">
        <view class="nav-back" @tap="goBack">‹</view>
        <view class="nav-mid">
          <text class="nav-title">官方客服</text>
          <text class="nav-sub">{{ statusLabel }}</text>
        </view>
        <text class="nav-link" @tap="goHistory">历史</text>
      </view>
    </view>

    <scroll-view
      class="msgs"
      scroll-y
      :scroll-into-view="bottomId"
      :style="{ paddingTop: navPad + 'px', paddingBottom: composerPad }"
    >
      <view v-if="readonly" class="tip">历史会话，仅供查看</view>
      <view v-else-if="!session || session.status === 'none'" class="tip">
        暂无进行中的对话，可开启新对话
      </view>
      <view v-else-if="session.status === 'bot'" class="tip">
        智能客服在线，输入「转人工」可联系人工客服
      </view>
      <view v-else-if="session.status === 'human'" class="tip">
        已转接人工客服，请等待回复
      </view>
      <view v-else-if="session.status === 'closed'" class="tip">
        当前对话已结束，可查看记录或开启新对话
      </view>

      <view
        v-for="m in messages"
        :key="m.id"
        class="row"
        :class="m.sender_role"
      >
        <view v-if="m.sender_role === 'system'" class="sys">{{ m.content }}</view>
        <template v-else>
          <view v-if="m.sender_role !== 'user'" class="avatar">{{ roleLetter(m.sender_role) }}</view>
          <view class="bubble">
            <text class="bubble-text">{{ m.content }}</text>
            <text class="time">{{ formatTime(m.created_at) }}</text>
          </view>
        </template>
      </view>
      <view id="msg-bottom" class="anchor" />
    </scroll-view>

    <view v-if="!readonly && session && (session.status === 'bot' || session.status === 'human')" class="composer">
      <view class="end-bar" @tap="endChat">结束当前对话</view>
      <view class="composer-row">
        <input
          v-model="draft"
          class="input"
          confirm-type="send"
          maxlength="1000"
          placeholder="请输入问题"
          placeholder-class="ph"
          :disabled="sending"
          @confirm="send"
        />
        <view class="send" :class="{ disabled: sending || !draft.trim() }" @tap="send">发送</view>
      </view>
    </view>
    <view v-else-if="!readonly && (!session || session.status === 'closed' || session.status === 'none')" class="composer closed">
      <view class="new-btn" @tap="startNew">开启新的对话</view>
    </view>
  </view>
</template>

<script setup>
import { computed, nextTick, ref } from 'vue'
import { onHide, onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'
import { subscribeRealtime } from '../../utils/realtime.js'
import { safeBack } from '../../utils/nav.js'

const statusBarHeight = ref(0)
const navPad = ref(88)
const sessionId = ref(null)
const specifiedId = ref(null)
const readonly = ref(false)
const session = ref(null)
const messages = ref([])
const draft = ref('')
const sending = ref(false)
const bottomId = ref('')
const composerPad = computed(() => (readonly.value ? '32rpx' : '200rpx'))
let timer = null
let stopRealtime = null
let loading = false
let pendingLoad = false
let lastStamp = ''

try {
  const info = uni.getSystemInfoSync()
  statusBarHeight.value = info.statusBarHeight || 0
  navPad.value = statusBarHeight.value + 48
} catch (e) {
  statusBarHeight.value = 0
}

const statusMap = {
  bot: '智能客服',
  human: '人工客服',
  closed: '已结束',
}

const statusLabel = ref('智能客服')

function goBack() {
  safeBack()
}

function goHistory() {
  uni.navigateTo({ url: '/pages/cs/history' })
}

function formatTime(v) {
  if (!v) return ''
  const s = String(v).replace('T', ' ')
  return s.length >= 16 ? s.slice(5, 16) : s
}

function roleLetter(role) {
  if (role === 'cs') return '人'
  return '智'
}

function stampOf(data) {
  const msgs = (data && data.messages) || []
  const last = msgs.length ? msgs[msgs.length - 1].id : 0
  return `${data?.id || 0}:${data?.status || ''}:${msgs.length}:${last}`
}

function applyData(data) {
  const stamp = stampOf(data)
  const changed = stamp !== lastStamp
  lastStamp = stamp
  if (!data || !data.id) {
    session.value = { status: 'none' }
    sessionId.value = null
    messages.value = []
    statusLabel.value = readonly.value ? '历史记录' : '官方客服'
    return
  }
  session.value = data
  sessionId.value = data.id
  messages.value = data.messages || []
  if (readonly.value) {
    statusLabel.value = '历史记录'
  } else {
    statusLabel.value = statusMap[data.status] || data.status
  }
  if (!changed) return
  nextTick(() => {
    bottomId.value = ''
    nextTick(() => {
      bottomId.value = 'msg-bottom'
    })
  })
}

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  if (loading) {
    pendingLoad = true
    return
  }
  loading = true
  try {
    let res
    if (specifiedId.value) {
      res = await api.csSession(specifiedId.value)
    } else if (sessionId.value) {
      res = await api.csSession(sessionId.value)
    } else {
      res = await api.csCurrent()
    }
    applyData(res.data)
  } catch (e) {
    // handled
  } finally {
    loading = false
    if (pendingLoad) {
      pendingLoad = false
      load()
    }
  }
}

async function send() {
  if (readonly.value) return
  const text = draft.value.trim()
  if (!text || sending.value || !sessionId.value) return
  if (session.value && session.value.status === 'closed') {
    uni.showToast({ title: '会话已结束', icon: 'none' })
    return
  }
  sending.value = true
  try {
    const res = await api.csSend(sessionId.value, { content: text })
    draft.value = ''
    applyData(res.data)
  } catch (e) {
    load()
  } finally {
    sending.value = false
  }
}

async function startNew() {
  specifiedId.value = null
  sessionId.value = null
  try {
    const res = await api.csStart()
    applyData(res.data)
    startPoll()
  } catch (e) {
    // handled
  }
}

function endChat() {
  if (readonly.value || !sessionId.value) return
  if (!session.value || session.value.status === 'closed') return
  uni.showModal({
    title: '结束对话',
    content: '确定结束当前对话吗？结束后可在历史记录中查看。',
    success: async (res) => {
      if (!res.confirm) return
      try {
        const r = await api.csClose(sessionId.value)
        applyData(r.data)
      } catch (e) {
        load()
      }
    },
  })
}

function startPoll() {
  stopPoll()
  if (readonly.value) return
  timer = setInterval(() => {
    if (!session.value || !['bot', 'human'].includes(session.value.status)) return
    load()
  }, 8000)
}

function stopPoll() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

function startRealtime() {
  stopRealtimeConn()
  if (readonly.value) return
  stopRealtime = subscribeRealtime((ev) => {
    if (ev.type === 'cs_message') load()
  })
}

function stopRealtimeConn() {
  if (stopRealtime) {
    stopRealtime()
    stopRealtime = null
  }
}

onLoad((query) => {
  if (query && query.id) {
    specifiedId.value = Number(query.id)
    readonly.value = query.history === '1' || query.history === 1
  }
})

onShow(() => {
  load()
  startPoll()
  startRealtime()
})

onHide(() => {
  stopPoll()
  stopRealtimeConn()
})
onUnload(() => {
  stopPoll()
  stopRealtimeConn()
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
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
  padding: 0 16rpx;
}
.nav-back {
  width: 64rpx;
  height: 64rpx;
  text-align: center;
  line-height: 58rpx;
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
  margin-top: 2rpx;
}
.nav-link {
  width: 80rpx;
  text-align: right;
  font-size: 26rpx;
  color: #e1251b;
  padding-right: 8rpx;
}
.msgs {
  height: 100vh;
  box-sizing: border-box;
  padding: 16rpx 24rpx;
}
.tip {
  text-align: center;
  font-size: 22rpx;
  color: #999;
  margin: 12rpx 0 20rpx;
}
.row {
  display: flex;
  margin-bottom: 20rpx;
  align-items: flex-start;
}
.row.user {
  justify-content: flex-end;
}
.row.system {
  justify-content: center;
}
.sys {
  font-size: 22rpx;
  color: #999;
  background: #eee;
  border-radius: 8rpx;
  padding: 8rpx 16rpx;
  max-width: 80%;
  text-align: center;
  line-height: 1.4;
}
.avatar {
  width: 64rpx;
  height: 64rpx;
  border-radius: 50%;
  background: #e1251b;
  color: #fff;
  font-size: 24rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 12rpx;
  flex-shrink: 0;
}
.row.cs .avatar {
  background: #409eff;
}
.bubble {
  max-width: 70%;
  background: #fff;
  border-radius: 16rpx;
  padding: 16rpx 20rpx;
}
.row.user .bubble {
  background: #e1251b;
}
.bubble-text {
  font-size: 28rpx;
  color: #222;
  line-height: 1.5;
  word-break: break-word;
}
.row.user .bubble-text {
  color: #fff;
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
  padding: 8rpx 24rpx 16rpx;
  padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
  background: #fff;
  border-top: 1rpx solid #f0f0f0;
}
.composer.closed {
  display: flex;
  justify-content: center;
  padding-top: 16rpx;
}
.end-bar {
  text-align: center;
  font-size: 24rpx;
  color: #999;
  padding: 8rpx 0 12rpx;
}
.composer-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.input {
  flex: 1;
  height: 72rpx;
  background: #f5f5f5;
  border-radius: 36rpx;
  padding: 0 28rpx;
  font-size: 28rpx;
}
.ph {
  color: #bbb;
}
.send {
  background: #e1251b;
  color: #fff;
  height: 72rpx;
  line-height: 72rpx;
  padding: 0 28rpx;
  border-radius: 36rpx;
  font-size: 28rpx;
  font-weight: 600;
}
.send.disabled {
  opacity: 0.5;
}
.new-btn {
  background: #e1251b;
  color: #fff;
  height: 72rpx;
  line-height: 72rpx;
  padding: 0 48rpx;
  border-radius: 36rpx;
  font-size: 28rpx;
  font-weight: 600;
}
</style>
