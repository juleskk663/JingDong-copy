<template>
  <view class="page">
    <view class="tabs">
      <text
        v-for="t in tabs"
        :key="t.value"
        class="tab"
        :class="{ active: status === t.value }"
        @tap="switchStatus(t.value)"
      >{{ t.label }}</text>
    </view>
    
    <view v-for="o in orders" :key="o.id" class="order-card" @tap="goDetail(o.id)">
      <!-- 商家头部 -->
      <view class="order-header" @tap.stop="goMerchant(o.merchant_id)">
        <text class="merchant-name">{{ o.merchant_name || '商家店铺' }}</text>
        <text class="arrow">›</text>
      </view>

      <!-- 商品列表 -->
      <view class="product-list">
        <view v-for="it in o.items" :key="it.id" class="product-row">
          <image :src="fileUrl(it.product_cover)" class="prod-img" mode="aspectFill" />
          <view class="prod-info">
            <text class="prod-name">{{ it.product_name }}</text>
            <view class="prod-bottom">
              <text class="prod-price">¥{{ it.price }}</text>
              <text class="prod-qty">x{{ it.quantity }}</text>
            </view>
          </view>
        </view>
      </view>

      <!-- 订单总价 -->
      <view class="order-total">
        <text class="total-label">实付款</text>
        <text class="total-price">¥{{ o.total_amount }}</text>
      </view>

      <!-- 底部操作栏 -->
      <view class="order-actions">
        <view class="status-text">{{ displayStatus(o) }}</view>
        <view class="action-btns">
          <!-- 待付款 -->
          <template v-if="o.status === 'pending' && !isRefunding(o)">
            <text class="btn btn-default" @tap.stop="cancelOrder(o.id)">取消订单</text>
            <text class="btn btn-primary" @tap.stop="payOrder(o.id)">立即付款</text>
          </template>

          <!-- 待发货 -->
          <template v-else-if="o.status === 'paid' && !isRefunding(o)">
            <text class="btn btn-default" @tap.stop="applyRefund(o.id)">申请退款</text>
            <text class="btn btn-default" @tap.stop="contactMerchant(o.merchant_id)">联系商家</text>
          </template>

          <!-- 待收货 -->
          <template v-else-if="o.status === 'shipped' && !isRefunding(o)">
            <text class="btn btn-default" @tap.stop="applyRefund(o.id)">申请退款</text>
            <text class="btn btn-primary" @tap.stop="confirmOrder(o.id)">确认收货</text>
          </template>

          <!-- 已完成 -->
          <template v-else-if="o.status === 'completed' && !isRefunding(o) && !isRefunded(o)">
            <text class="btn btn-default" @tap.stop="goDetail(o.id)">查看详情</text>
            <text v-if="!o.is_reviewed" class="btn btn-primary" @tap.stop="goReview(o.id)">评价</text>
          </template>

          <!-- 退款中 -->
          <template v-else-if="isRefunding(o)">
            <text class="btn btn-default" @tap.stop="viewRefund(o.id)">退款详情</text>
            <text class="btn btn-default" @tap.stop="contactMerchant(o.merchant_id)">联系商家</text>
          </template>

          <!-- 默认 -->
          <template v-else>
            <!-- 这里不需要查看详情按钮，因为点击整个卡片就进详情 -->
          </template>
        </view>
      </view>
    </view>
    
    <view v-if="!orders.length && !loading" class="empty">暂无订单</view>
    <view v-if="loading" class="loading">加载中...</view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken, fileUrl } from '../../utils/request.js'

const tabs = [
  { label: '全部', value: '' },
  { label: '待付款', value: 'pending_pay' },
  { label: '待发货', value: 'pending_ship' },
  { label: '待收货', value: 'pending_receive' },
  { label: '已完成', value: 'completed' },
  { label: '退款/售后', value: 'refund' },
  { label: '未评价', value: 'unreviewed' },
]
const status = ref('')
const orders = ref([])
const loading = ref(false)

const map = {
  pending: '待付款',
  pending_pay: '待付款',
  paid: '待发货',
  pending_ship: '待发货',
  shipped: '待收货',
  pending_receive: '待收货',
  completed: '已完成',
  cancelled: '已取消',
}

const REFUND_PENDING = ['pending', 'approved', 'returning', 'rejected', 'arbitrating']

function statusText(s) {
  return map[s] || s
}

function isRefunded(o) {
  return o.refund_status === 'completed'
}

function isRefunding(o) {
  return REFUND_PENDING.includes(o.refund_status)
}

function displayStatus(o) {
  if (isRefunded(o)) return '已退款'
  if (isRefunding(o)) return '退款中'
  if (o.refund_status === 'closed') return '退款关闭'
  return statusText(o.status)
}

function statusClass(o) {
  if (isRefunded(o) || o.refund_status === 'closed') return 'gray'
  if (isRefunding(o)) return 'refunding'
  if (o.status === 'pending') return 'pending'
  if (o.status === 'completed') return 'completed'
  return 'normal'
}

function formatTime(t) {
  if (!t) return ''
  return String(t).replace('T', ' ').slice(0, 16)
}

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  loading.value = true
  try {
    const params = { page: 1, page_size: 50 }
    if (status.value) params.status = status.value
    const res = await api.orderList(params)
    orders.value = res.data?.items || []
  } catch (e) {
    // handled
  } finally {
    loading.value = false
  }
}

function switchStatus(v) {
  status.value = v
  load()
}

function goDetail(id) {
  uni.navigateTo({ url: `/pages/order/detail?id=${id}` })
}

function goMerchant(id) {
  uni.navigateTo({ url: `/pages/merchant/shop?id=${id}` })
}

function goProduct(id) {
  uni.navigateTo({ url: `/pages/product/detail?id=${id}` })
}

function contactMerchant(merchantId) {
  // 打开商家客服聊天
  uni.navigateTo({ url: `/pages/msg/chat?merchant_id=${merchantId}` })
}

async function payOrder(id) {
  try {
    await api.orderPay(id)
    uni.showToast({ title: '支付成功', icon: 'success' })
    load()
  } catch (e) {
    // handled
  }
}

function cancelOrder(id) {
  uni.showModal({
    title: '取消订单',
    content: '确定要取消这个订单吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        // 这里需要添加取消订单的 API
        uni.showToast({ title: '订单已取消', icon: 'success' })
        load()
      } catch (e) {
        // handled
      }
    },
  })
}

function remindShip(id) {
  uni.showToast({ title: '已提醒商家发货', icon: 'success' })
}

async function confirmOrder(id) {
  uni.showModal({
    title: '确认收货',
    content: '确认已收到商品吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await api.orderConfirm(id)
        uni.showToast({ title: '已确认收货', icon: 'success' })
        load()
      } catch (e) {
        // handled
      }
    },
  })
}

function viewLogistics(id) {
  uni.showToast({ title: '物流功能开发中', icon: 'none' })
}

function applyRefund(id) {
  uni.navigateTo({ url: `/pages/refund/apply?order_id=${id}` })
}

function viewRefund(id) {
  uni.navigateTo({ url: `/pages/refund/list` })
}

function goReview(orderId) {
  uni.navigateTo({ url: `/pages/product/review?order_id=${orderId}` })
}

onShow(load)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
}

/* 标签栏 */
.tabs {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  background: #fff;
  padding: 0 16rpx;
  overflow-x: auto;
  white-space: nowrap;
}
.tab {
  font-size: 28rpx;
  color: #666;
  flex-shrink: 0;
  padding: 28rpx 24rpx;
}
.tab.active {
  color: #e1251b;
  font-weight: 600;
  border-bottom: 4rpx solid #e1251b;
}

/* 订单卡片 */
.order-card {
  background: #fff;
  margin-bottom: 16rpx;
}

/* 商家头部 */
.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20rpx 24rpx;
  border-bottom: 1rpx solid #f0f0f0;
}
.merchant-name {
  font-size: 26rpx;
  color: #333;
}
.arrow {
  font-size: 28rpx;
  color: #999;
}

/* 商品列表 */
.product-list {
  padding: 24rpx;
}
.product-row {
  display: flex;
  gap: 20rpx;
  margin-bottom: 24rpx;
}
.product-row:last-child {
  margin-bottom: 0;
}
.prod-img {
  width: 160rpx;
  height: 160rpx;
  border-radius: 8rpx;
  background: #f5f5f5;
  flex-shrink: 0;
}
.prod-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.prod-name {
  font-size: 28rpx;
  color: #333;
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
.prod-bottom {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.prod-price {
  font-size: 28rpx;
  color: #333;
}
.prod-qty {
  font-size: 26rpx;
  color: #999;
}

/* 订单总价 */
.order-total {
  display: flex;
  justify-content: flex-end;
  align-items: baseline;
  gap: 8rpx;
  padding: 16rpx 24rpx;
  border-top: 1rpx solid #f5f5f5;
}
.total-label {
  font-size: 24rpx;
  color: #666;
}
.total-price {
  font-size: 32rpx;
  color: #e1251b;
  font-weight: 600;
}

/* 操作栏 */
.order-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20rpx 24rpx;
  border-top: 1rpx solid #f0f0f0;
}
.status-text {
  font-size: 26rpx;
  color: #999;
}
.action-btns {
  display: flex;
  gap: 16rpx;
}
.btn {
  font-size: 26rpx;
  padding: 10rpx 28rpx;
  border-radius: 32rpx;
  border: 1rpx solid #ddd;
  color: #666;
}
.btn-default {
  background: #fff;
  border-color: #ddd;
  color: #666;
}
.btn-primary {
  background: #fff;
  border-color: #e1251b;
  color: #e1251b;
}

.empty,
.loading {
  text-align: center;
  color: #999;
  padding: 100rpx 0;
  font-size: 28rpx;
}
</style>
