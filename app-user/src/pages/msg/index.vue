<template>
  <view class="page">
    <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
      <text class="nav-title">消息</text>
    </view>

    <view v-if="!loggedIn" class="guest" :style="{ paddingTop: navPad + 'px' }">
      <text class="guest-title">登录后查看消息</text>
      <text class="guest-sub">与商家沟通、查看评价互动</text>
      <view class="guest-btn" @tap="goLogin">去登录</view>
    </view>

    <template v-else>
      <view class="cats" :style="{ paddingTop: navPad + 'px' }">
        <view
          v-for="c in cats"
          :key="c.key"
          class="cat"
          :class="{ on: tab === c.key, muted: c.soon }"
          @tap="switchTab(c)"
        >
          <view class="cat-icon">{{ c.icon }}</view>
          <text class="cat-name">{{ c.name }}</text>
          <view v-if="c.key === 'chat' && unread.chat" class="dot">{{ unread.chat }}</view>
          <view v-if="c.key === 'interact' && unread.interact" class="dot">{{ unread.interact }}</view>
          <view v-if="c.key === 'remind' && unread.remind" class="dot">{{ unread.remind }}</view>
        </view>
      </view>

      <scroll-view v-if="tab === 'chat'" class="list" scroll-y>
        <view v-if="!conversations.length" class="empty">暂无会话</view>
        <view
          v-for="item in conversations"
          :key="item.type + '-' + (item.id || 'official')"
          class="row"
          :class="{ pinned: item.pinned }"
          @tap="openConv(item)"
        >
          <view class="avatar" :class="{ official: item.type === 'official' }">
            {{ letter(item.title) }}
          </view>
          <view class="mid">
            <view class="name-row">
              <text class="name">{{ item.title }}</text>
              <text v-if="item.pinned" class="pin">置顶</text>
            </view>
            <text class="preview">{{ convPreview(item) }}</text>
          </view>
          <view class="right">
            <text class="time">{{ formatDay(item.last_message_at) }}</text>
            <view v-if="item.unread" class="badge">{{ item.unread > 99 ? '99+' : item.unread }}</view>
            <text
              v-if="item.type === 'merchant'"
              class="del-btn"
              @tap.stop="removeConv(item)"
            >删除</text>
          </view>
        </view>
        <view v-if="conversations.length" class="end-tip">没有更多消息了</view>
      </scroll-view>

      <scroll-view v-else-if="tab === 'remind'" class="list" scroll-y>
        <view v-if="!reminders.length" class="empty">暂无提醒</view>
        <view v-for="n in reminders" :key="n.id" class="swipe">
          <view
            class="row interact"
            :class="{ unread: !n.is_read }"
            @tap="openReminder(n)"
          >
            <view class="avatar official">{{ n.kind === 'coupon_expire' ? '券' : '秒' }}</view>
            <view class="mid">
              <text class="name">{{ n.title || '限时秒杀' }}</text>
              <text class="preview">{{ n.preview }}</text>
            </view>
            <text class="time">{{ formatDay(n.created_at) }}</text>
          </view>
        </view>
      </scroll-view>

      <scroll-view v-else class="list" scroll-y>
        <view v-if="!interactions.length" class="empty">暂无互动</view>
        <view v-for="n in interactions" :key="n.id" class="swipe">
          <view
            class="row interact"
            :class="{ unread: !n.is_read }"
            :style="{ transform: 'translateX(' + (openKey === 'n-' + n.id ? '-160rpx' : '0') + ')' }"
            @touchstart="onStart($event, n, true)"
            @touchmove="onMove"
            @touchend="onEnd(n, true)"
            @tap="openInteract(n)"
          >
            <view class="avatar">{{ letter(n.actor_nickname) }}</view>
            <view class="mid">
              <text class="name">{{ n.actor_nickname }}</text>
              <text class="preview">{{ interactText(n) }}</text>
              <text class="goods">{{ n.product_title }}</text>
            </view>
            <text class="time">{{ formatDay(n.created_at) }}</text>
          </view>
          <view v-if="n.kind !== 'like'" class="inline-reply" @tap.stop>
            <input
              class="inline-input"
              :value="replyDraft[n.id] || ''"
              placeholder="回复这条评论"
              placeholder-class="ph"
              confirm-type="send"
              @input="replyDraft[n.id] = $event.detail.value"
              @confirm="replyInteract(n)"
            />
            <text class="inline-send" @tap="replyInteract(n)">回复</text>
          </view>
          <view class="del" @tap.stop="removeInteract(n)">删除</view>
        </view>
      </scroll-view>
    </template>

    <TabBar current="msg" />
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onHide, onShow, onUnload } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, getToken } from '../../utils/request.js'
import { subscribeRealtime } from '../../utils/realtime.js'

const statusBarHeight = ref(20)
const navPad = ref(88)
const loggedIn = ref(false)
const tab = ref('chat')
const conversations = ref([])
const interactions = ref([])
const reminders = ref([])
const unread = ref({ chat: 0, interact: 0, remind: 0 })
const openKey = ref('')
const replyDraft = ref({})
let startX = 0
let moved = false
let touching = null
let stopRealtime = null

const cats = [
  { key: 'chat', name: '会话', icon: '💬' },
  { key: 'logistics', name: '物流', icon: '📦', soon: true },
  { key: 'remind', name: '提醒', icon: '🔔' },
  { key: 'offer', name: '优惠', icon: '🏷', soon: true },
  { key: 'interact', name: '互动', icon: '♡' },
]

function letter(s) {
  return String(s || '?').charAt(0)
}

function rowKey(item, isNotify) {
  return isNotify ? 'n-' + item.id : item.type + '-' + item.id
}

function formatDay(v) {
  if (!v) return ''
  const s = String(v).replace('T', ' ')
  return s.slice(0, 10)
}

function interactText(n) {
  if (n.kind === 'like') return '赞了你的评价'
  if (n.kind === 'reply') return `回复了你：${n.preview || ''}`
  return `评论了你：${n.preview || ''}`
}

function switchTab(c) {
  if (c.soon) {
    uni.showToast({ title: '即将上线', icon: 'none' })
    return
  }
  tab.value = c.key
  openKey.value = ''
}

function goLogin() {
  uni.navigateTo({ url: '/pages/auth/login' })
}

function onStart(e, item, isNotify) {
  startX = e.changedTouches?.[0]?.clientX || 0
  moved = false
  touching = rowKey(item, isNotify)
}

function onMove(e) {
  const x = e.changedTouches?.[0]?.clientX || 0
  if (Math.abs(x - startX) > 12) moved = true
}

function onEnd(item, isNotify) {
  const key = rowKey(item, isNotify)
  if (!moved) {
    if (openKey.value && openKey.value !== key) openKey.value = ''
    touching = null
    return
  }
  const end = arguments[0]
  // 用最后一次 move 不够可靠，这里根据 open 切换：左滑打开
  openKey.value = openKey.value === key ? '' : key
  touching = null
}

function convPreview(item) {
  if (item.type === 'official') {
    if (item.status === 'none') return '有问题找官方客服'
    if (item.status === 'closed') return item.preview || '对话已结束，点击开启新对话'
    return item.preview || '进行中'
  }
  return item.preview || '暂无消息'
}

function openConv(item) {
  if (openKey.value) {
    openKey.value = ''
    return
  }
  if (item.type === 'official') {
    uni.navigateTo({ url: '/pages/cs/chat' })
    return
  }
  uni.navigateTo({ url: `/pages/msg/chat?merchant_id=${item.merchant_id}` })
}

function openReminder(n) {
  api.inboxReadReminder(n.id).catch(() => {})
  if (n.kind === 'coupon_expire') {
    uni.navigateTo({ url: '/pages/user/coupons' })
    return
  }
  if (n.activity_id) {
    uni.navigateTo({ url: `/pages/activity/detail?id=${n.activity_id}` })
    return
  }
  if (n.product_id) {
    uni.navigateTo({ url: `/pages/product/detail?id=${n.product_id}` })
  }
}

function openInteract(n) {
  if (openKey.value) {
    openKey.value = ''
    return
  }
  api.inboxReadInteract(n.id).catch(() => {})
  if (!n.product_id) return
  uni.navigateTo({ url: `/pages/product/detail?id=${n.product_id}` })
}

function removeConv(item) {
  if (item.pinned || item.type === 'official') {
    uni.showToast({ title: '官方客服置顶，不可删除', icon: 'none' })
    return
  }
  uni.showModal({
    title: '删除会话',
    content: '删除后该店铺的聊天记录将清除，再次咨询会开始新对话',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await api.inboxDeleteConv(item.type, item.id)
        openKey.value = ''
        load()
        uni.showToast({ title: '已删除', icon: 'none' })
      } catch (e) {
        // handled
      }
    },
  })
}

async function replyInteract(n) {
  const text = (replyDraft.value[n.id] || '').trim()
  if (!text) {
    uni.showToast({ title: '请输入回复', icon: 'none' })
    return
  }
  try {
    await api.inboxReplyInteract(n.id, { content: text })
    replyDraft.value = { ...replyDraft.value, [n.id]: '' }
    uni.showToast({ title: '已回复', icon: 'success' })
    load()
  } catch (e) {
    // handled
  }
}

function removeInteract(n) {
  uni.showModal({
    title: '删除通知',
    content: '确定删除这条互动吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await api.inboxDeleteInteract(n.id)
        openKey.value = ''
        load()
      } catch (e) {
        // handled
      }
    },
  })
}

async function load() {
  loggedIn.value = !!getToken()
  if (!loggedIn.value) return
  try {
    const [cRes, iRes, rRes, uRes] = await Promise.all([
      api.inboxConversations(),
      api.inboxInteractions({ page: 1, page_size: 50 }),
      api.inboxReminders({ page: 1, page_size: 50 }),
      api.inboxUnread(),
    ])
    conversations.value = cRes.data.items || []
    interactions.value = iRes.data.items || []
    reminders.value = rRes.data?.items || []
    unread.value = {
      chat: uRes.data?.chat || 0,
      interact: uRes.data?.interact || 0,
      remind: uRes.data?.remind || 0,
    }
  } catch (e) {
    conversations.value = []
    interactions.value = []
    reminders.value = []
  }
}

onShow(() => {
  const sys = uni.getSystemInfoSync()
  statusBarHeight.value = sys.statusBarHeight || 20
  navPad.value = (sys.statusBarHeight || 20) + 44
  load()
  if (stopRealtime) stopRealtime()
  stopRealtime = subscribeRealtime((ev) => {
    if (ev.type === 'cs_message' || ev.type === 'merchant_message') load()
  })
})

onHide(() => {
  if (stopRealtime) {
    stopRealtime()
    stopRealtime = null
  }
})

onUnload(() => {
  if (stopRealtime) {
    stopRealtime()
    stopRealtime = null
  }
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 120rpx;
}
.nav {
  position: fixed;
  left: 0;
  right: 0;
  z-index: 20;
  background: #fff;
}
.nav-title {
  display: block;
  text-align: center;
  height: 88rpx;
  line-height: 88rpx;
  font-size: 34rpx;
  font-weight: 700;
  color: #222;
}
.guest {
  padding: 160rpx 40rpx;
  text-align: center;
}
.guest-title {
  display: block;
  font-size: 32rpx;
  font-weight: 600;
  color: #333;
}
.guest-sub {
  display: block;
  margin-top: 12rpx;
  color: #999;
  font-size: 24rpx;
}
.guest-btn {
  display: inline-block;
  margin-top: 40rpx;
  background: #e1251b;
  color: #fff;
  padding: 16rpx 48rpx;
  border-radius: 36rpx;
}
.cats {
  display: flex;
  background: #fff;
  padding: 12rpx 0 20rpx;
}
.cat {
  flex: 1;
  text-align: center;
  position: relative;
}
.cat-icon {
  font-size: 40rpx;
  line-height: 1.2;
}
.cat-name {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: #666;
}
.cat.on .cat-name {
  color: #e1251b;
  font-weight: 600;
}
.cat.muted {
  opacity: 0.55;
}
.dot {
  position: absolute;
  top: 0;
  right: 18rpx;
  min-width: 28rpx;
  height: 28rpx;
  line-height: 28rpx;
  padding: 0 8rpx;
  border-radius: 14rpx;
  background: #e1251b;
  color: #fff;
  font-size: 18rpx;
}
.list {
  height: calc(100vh - 280rpx);
}
.empty {
  text-align: center;
  color: #bbb;
  padding: 80rpx 0;
  font-size: 26rpx;
}
.swipe {
  position: relative;
  overflow: hidden;
  background: #fff;
}
.del {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  width: 160rpx;
  background: #e1251b;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 28rpx;
}
.row {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 20rpx;
  padding: 24rpx 28rpx;
  background: #fff;
  border-bottom: 1rpx solid #f3f3f3;
  transition: transform 0.2s;
}
.row.unread {
  background: #fffaf8;
}
.avatar {
  width: 88rpx;
  height: 88rpx;
  border-radius: 16rpx;
  background: #e1251b;
  color: #fff;
  font-size: 36rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.avatar.official {
  background: #2d8cf0;
}
.mid {
  flex: 1;
  min-width: 0;
}
.name {
  display: block;
  font-size: 30rpx;
  font-weight: 600;
  color: #222;
}
.name-row {
  display: flex;
  align-items: center;
  gap: 10rpx;
}
.name-row .name {
  display: inline;
}
.pin {
  font-size: 20rpx;
  color: #e1251b;
  background: #fff5f4;
  border-radius: 6rpx;
  padding: 2rpx 8rpx;
}
.row.pinned {
  background: #fff;
}
.preview {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #999;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.goods {
  display: block;
  margin-top: 4rpx;
  font-size: 22rpx;
  color: #bbb;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.right {
  flex-shrink: 0;
  text-align: right;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8rpx;
}
.time {
  font-size: 22rpx;
  color: #bbb;
}
.del-btn {
  font-size: 22rpx;
  color: #e1251b;
  border: 1rpx solid #e1251b;
  border-radius: 24rpx;
  padding: 4rpx 16rpx;
  line-height: 1.4;
}
.badge {
  display: inline-block;
  margin-top: 8rpx;
  min-width: 32rpx;
  height: 32rpx;
  line-height: 32rpx;
  padding: 0 8rpx;
  border-radius: 16rpx;
  background: #e1251b;
  color: #fff;
  font-size: 20rpx;
  text-align: center;
}
.inline-reply {
  position: relative;
  z-index: 1;
  display: flex;
  gap: 12rpx;
  align-items: center;
  padding: 0 28rpx 20rpx 136rpx;
  background: #fff;
  border-bottom: 1rpx solid #f3f3f3;
}
.inline-input {
  flex: 1;
  height: 56rpx;
  background: #f5f5f5;
  border-radius: 28rpx;
  padding: 0 20rpx;
  font-size: 24rpx;
}
.inline-send {
  font-size: 24rpx;
  color: #e1251b;
}
.ph {
  color: #bbb;
}
.end-tip {
  text-align: center;
  color: #ccc;
  font-size: 22rpx;
  padding: 24rpx 0 40rpx;
}
</style>
