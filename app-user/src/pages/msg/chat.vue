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
        
        <!-- 订单卡片消息 -->
        <view v-if="m.message_type === 'order_card'" class="bubble order-bubble">
          <view class="order-card-msg">
            <view class="order-card-header">
              <text class="order-card-title">📦 订单信息</text>
              <text class="order-no-card">{{ parseOrderData(m).order_no }}</text>
            </view>
            <view v-for="item in parseOrderData(m).items" :key="item.id" class="order-card-item">
              <image :src="fileUrl(item.product_cover)" class="item-img" mode="aspectFill" />
              <view class="item-info">
                <text class="item-name">{{ item.product_name }}</text>
                <text class="item-price">¥{{ item.price }} x{{ item.quantity }}</text>
              </view>
            </view>
            <view class="order-card-footer">
              <text class="order-status-card">{{ orderStatusText(parseOrderData(m).status) }}</text>
              <text class="order-total-card">¥{{ parseOrderData(m).total_amount }}</text>
            </view>
          </view>
          <text class="time">{{ formatTime(m.created_at) }}</text>
        </view>
        
        <!-- 普通消息 -->
        <view v-else class="bubble" :class="{ welcome: isWelcome(m) }">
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
        <view class="plus-btn" @tap="toggleMenu">+</view>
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

    <!-- 扩展功能菜单 -->
    <view v-if="showMenu" class="menu-mask" @tap="toggleMenu">
      <view class="menu-panel" @tap.stop>
        <view class="menu-item" @tap="openOrderSelect">
          <text class="menu-icon">📦</text>
          <text class="menu-label">订单咨询</text>
        </view>
      </view>
    </view>

    <!-- 订单选择弹窗 -->
    <view v-if="showOrderSelect" class="order-mask" @tap="closeOrderSelect">
      <view class="order-panel" @tap.stop>
        <view class="order-header">
          <text class="order-title">选择要咨询的订单</text>
          <text class="order-close" @tap="closeOrderSelect">✕</text>
        </view>
        <scroll-view class="order-list" scroll-y>
          <view v-if="loadingOrders" class="order-loading">加载中...</view>
          <view v-else-if="!orders.length" class="order-empty">暂无订单</view>
          <view
            v-for="order in orders"
            :key="order.id"
            class="order-card"
            @tap="sendOrderCard(order)"
          >
            <view class="order-info">
              <text class="order-no">订单号：{{ order.order_no }}</text>
              <text class="order-status">{{ orderStatusText(order.status) }}</text>
            </view>
            <view v-for="item in order.items" :key="item.id" class="order-product">
              <image :src="fileUrl(item.product_cover)" class="order-img" mode="aspectFill" />
              <view class="order-detail">
                <text class="order-name">{{ item.product_name }}</text>
                <text class="order-price">¥{{ item.price }} × {{ item.quantity }}</text>
              </view>
            </view>
            <view class="order-total">订单金额：¥{{ order.total_amount }}</view>
          </view>
        </scroll-view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { nextTick, ref } from 'vue'
import { onHide, onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import { api, getToken, fileUrl } from '../../utils/request.js'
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
const showMenu = ref(false)
const showOrderSelect = ref(false)
const orders = ref([])
const loadingOrders = ref(false)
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

function toggleMenu() {
  showMenu.value = !showMenu.value
  if (showMenu.value) {
    showOrderSelect.value = false
  }
}

function orderStatusText(status) {
  const map = {
    pending: '待付款',
    paid: '待发货',
    pending_ship: '待发货',
    shipped: '待收货',
    pending_receive: '待收货',
    completed: '已完成',
    refunding: '退款中',
    refunded: '已退款',
    cancelled: '已取消',
  }
  return map[status] || status
}

async function openOrderSelect() {
  showMenu.value = false
  showOrderSelect.value = true
  loadingOrders.value = true
  try {
    const res = await api.orderList({ page: 1, page_size: 20 })
    // 筛选该商家的订单
    const allOrders = res.data.items || []
    orders.value = allOrders.filter(o => o.merchant_id === merchantId.value)
  } catch (e) {
    uni.showToast({ title: '加载订单失败', icon: 'none' })
  } finally {
    loadingOrders.value = false
  }
}

function closeOrderSelect() {
  showOrderSelect.value = false
}

function parseOrderData(message) {
  try {
    if (message.extra_data) {
      return JSON.parse(message.extra_data)
    }
  } catch (e) {
    console.error('解析订单数据失败:', e)
  }
  return { order_no: '', items: [], status: '', total_amount: 0 }
}

function sendOrderCard(order) {
  closeOrderSelect()
  
  // 准备订单数据
  const orderData = {
    id: order.id,
    order_no: order.order_no,
    status: order.status,
    total_amount: order.total_amount,
    items: order.items,
    merchant_id: order.merchant_id,
    merchant_name: order.merchant_name,
    created_at: order.created_at,
  }
  
  // 发送订单卡片消息
  if (!sessionId.value) {
    uni.showToast({ title: '会话未建立', icon: 'none' })
    return
  }
  
  sending.value = true
  api.inboxSend(sessionId.value, {
    content: `【订单咨询】订单号：${order.order_no}`,
    message_type: 'order_card',
    extra_data: JSON.stringify(orderData),
  }).then(res => {
    applySession(res.data)
  }).catch(() => {
    refresh()
  }).finally(() => {
    sending.value = false
  })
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
.plus-btn {
  width: 72rpx;
  height: 72rpx;
  background: #f5f5f5;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 48rpx;
  color: #666;
  line-height: 1;
  flex-shrink: 0;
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

/* 订单卡片样式 */
.order-bubble {
  max-width: 85%;
  padding: 0;
  overflow: hidden;
}
.order-card-msg {
  background: #fff;
}
.row.user .order-card-msg {
  background: #fff;
}
.order-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20rpx;
  border-bottom: 1rpx solid #f0f0f0;
}
.order-card-title {
  font-size: 28rpx;
  font-weight: 600;
  color: #333;
}
.order-no-card {
  font-size: 24rpx;
  color: #999;
}
.order-card-item {
  display: flex;
  gap: 16rpx;
  padding: 20rpx;
  border-bottom: 1rpx solid #f5f5f5;
}
.item-img {
  width: 120rpx;
  height: 120rpx;
  border-radius: 8rpx;
  background: #f5f5f5;
  flex-shrink: 0;
}
.item-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 8rpx;
}
.item-name {
  font-size: 26rpx;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.item-price {
  font-size: 24rpx;
  color: #999;
}
.order-card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20rpx;
  background: #fafafa;
}
.order-status-card {
  font-size: 24rpx;
  color: #666;
}
.order-total-card {
  font-size: 32rpx;
  color: #333;
  font-weight: 600;
}
.order-bubble .time {
  padding: 12rpx 20rpx;
  color: #999;
}

/* 扩展菜单 */
.menu-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 100;
  display: flex;
  align-items: flex-end;
}
.menu-panel {
  background: #fff;
  width: 100%;
  border-radius: 32rpx 32rpx 0 0;
  padding: 32rpx 24rpx;
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom));
  display: flex;
  flex-wrap: wrap;
  gap: 24rpx;
}
.menu-item {
  width: calc(25% - 18rpx);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12rpx;
}
.menu-icon {
  font-size: 64rpx;
  width: 96rpx;
  height: 96rpx;
  background: #f5f5f5;
  border-radius: 20rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.menu-label {
  font-size: 24rpx;
  color: #666;
}

/* 订单选择弹窗 */
.order-mask {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 101;
  display: flex;
  align-items: center;
  justify-content: center;
}
.order-panel {
  background: #fff;
  width: 90%;
  max-height: 80vh;
  border-radius: 24rpx;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.order-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 32rpx 24rpx;
  border-bottom: 1rpx solid #f0f0f0;
}
.order-title {
  font-size: 32rpx;
  font-weight: 700;
  color: #222;
}
.order-close {
  font-size: 36rpx;
  color: #999;
  width: 48rpx;
  text-align: center;
}
.order-list {
  flex: 1;
  padding: 24rpx;
}
.order-loading,
.order-empty {
  text-align: center;
  padding: 80rpx 0;
  font-size: 28rpx;
  color: #999;
}
.order-card {
  background: #f9f9f9;
  border-radius: 16rpx;
  padding: 24rpx;
  margin-bottom: 24rpx;
}
.order-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16rpx;
}
.order-no {
  font-size: 24rpx;
  color: #666;
}
.order-status {
  font-size: 24rpx;
  color: #e1251b;
  font-weight: 600;
}
.order-product {
  display: flex;
  gap: 16rpx;
  margin-bottom: 16rpx;
}
.order-img {
  width: 120rpx;
  height: 120rpx;
  border-radius: 12rpx;
  background: #f0f0f0;
  flex-shrink: 0;
}
.order-detail {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 8rpx;
}
.order-name {
  font-size: 26rpx;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.order-price {
  font-size: 24rpx;
  color: #999;
}
.order-total {
  text-align: right;
  font-size: 28rpx;
  color: #e1251b;
  font-weight: 700;
  padding-top: 12rpx;
  border-top: 1rpx solid #eee;
}
</style>
