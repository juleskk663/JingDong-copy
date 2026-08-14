<template>
  <view class="page" v-if="order">
    <view class="card">
      <text class="status" :class="statusClass(order)">{{ displayStatus(order) }}</text>
      <text class="tip">{{ displayTip(order) }}</text>
      <text class="meta">订单号 #{{ order.id }}</text>
      <text class="meta">地址：{{ order.address }}</text>
      <text v-if="order.paid_at" class="meta">支付时间：{{ formatTime(order.paid_at) }}</text>
    </view>
    <view class="card" v-for="it in order.items" :key="it.id" @tap="goProduct(it.product_id)">
      <view class="item-row">
        <view class="item-body">
          <text class="title">{{ it.product_title }}</text>
          <text class="meta">x{{ it.quantity }} · ¥{{ it.price }}</text>
        </view>
        <view
          v-if="canReviewItem(it)"
          class="review-btn"
          @tap.stop="goReview(it.product_id)"
        >写评价</view>
        <view
          v-else-if="canAppendItem(it)"
          class="review-btn"
          @tap.stop="goAppend(it)"
        >追评</view>
        <text v-else-if="it.reviewed" class="reviewed">{{ it.appended ? '已追评' : '已评价' }}</text>
      </view>
    </view>
    <view class="card">
      <text class="amount">合计 ¥{{ order.total_amount }}</text>
    </view>
    <view class="actions">
      <view v-if="order.status === 'pending_pay'" class="btn" @tap="pay">去支付</view>
      <view v-if="order.status === 'pending_receive'" class="btn" @tap="confirm">确认收货</view>
      <view
        v-if="canApplyRefund(order)"
        class="btn ghost"
        @tap="goRefund"
      >申请退款</view>
      <view
        v-if="order.refund_id"
        class="btn ghost"
        @tap="goRefundList"
      >查看退款</view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api } from '../../utils/request.js'

const order = ref(null)
let orderId = 0

const map = {
  pending_pay: '待付款',
  pending_ship: '待发货',
  pending_receive: '待收货',
  completed: '已完成',
  cancelled: '已取消',
}

const tips = {
  pending_pay: '请尽快完成支付',
  pending_ship: '已支付，等待商家发货',
  pending_receive: '商家已发货，确认无误后可确认收货',
  completed: '交易完成',
  cancelled: '订单已取消',
}

const reviewable = ['pending_receive', 'completed']

const REFUND_PENDING = ['pending', 'approved', 'returning', 'rejected', 'arbitrating']

function statusText(s) {
  return map[s] || s
}

function statusTip(s) {
  return tips[s] || ''
}

function isRefunded(o) {
  return o && o.refund_status === 'completed'
}

function isRefunding(o) {
  return o && REFUND_PENDING.includes(o.refund_status)
}

function displayStatus(o) {
  if (isRefunded(o)) return '已退款'
  if (isRefunding(o)) return '待退款'
  if (o.refund_status === 'closed') return '退款关闭'
  return statusText(o.status)
}

function displayTip(o) {
  if (isRefunded(o)) return '退款已完成'
  if (o.refund_status === 'pending') return '商家审核中，可在退款列表催办'
  if (o.refund_status === 'approved') return '商家已同意，请寄回商品'
  if (o.refund_status === 'returning') return '寄回中，等待商家确认'
  if (o.refund_status === 'rejected') return '商家已拒绝，可申请客服介入'
  if (o.refund_status === 'arbitrating') return '客服仲裁中'
  if (o.refund_status === 'closed') return '平台维持商家决定，退款已关闭'
  return statusTip(o.status)
}

function statusClass(o) {
  if (isRefunded(o) || (o && o.refund_status === 'closed')) return 'gray'
  if (isRefunding(o)) return 'refunding'
  return ''
}

function canApplyRefund(o) {
  if (!o) return false
  if (!['pending_receive', 'completed', 'pending_ship'].includes(o.status)) return false
  // 已有进行中的退款或已退款完成，不再重复申请
  if (['pending', 'approved', 'returning', 'arbitrating', 'completed'].includes(o.refund_status)) {
    return false
  }
  return true
}

function formatTime(v) {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(0, 19)
}

function canReviewItem(it) {
  return order.value && reviewable.includes(order.value.status) && !it.reviewed
}

function canAppendItem(it) {
  return order.value && reviewable.includes(order.value.status) && it.reviewed && !it.appended
}

function goAppend(it) {
  const rid = it.review_id ? `&review_id=${it.review_id}` : ''
  uni.navigateTo({ url: `/pages/product/append?id=${it.product_id}${rid}` })
}

async function load() {
  const res = await api.orderDetail(orderId)
  order.value = res.data
}

async function pay() {
  try {
    await api.orderPay(orderId)
    uni.showToast({ title: '支付成功，等待商家发货', icon: 'none' })
    load()
  } catch (e) {
    // handled
  }
}

async function confirm() {
  try {
    await api.orderConfirm(orderId)
    uni.showToast({ title: '已确认收货', icon: 'success' })
    load()
  } catch (e) {
    // handled
  }
}

function goRefund() {
  uni.navigateTo({ url: `/pages/refund/apply?order_id=${orderId}` })
}

function goRefundList() {
  uni.navigateTo({ url: '/pages/refund/list' })
}

function goReview(productId) {
  uni.navigateTo({ url: `/pages/product/review?id=${productId}` })
}

function goProduct(productId) {
  if (!productId) return
  uni.navigateTo({ url: `/pages/product/detail?id=${productId}` })
}

onLoad((q) => {
  orderId = Number(q.id)
  load()
})

onShow(() => {
  if (orderId) load()
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 16rpx;
  padding-bottom: 160rpx;
}
.card {
  background: #fff;
  border-radius: 12rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
}
.status {
  font-size: 34rpx;
  font-weight: 700;
  color: #e1251b;
  display: block;
}
.status.gray {
  color: #999;
}
.status.refunding {
  color: #c45c00;
}
.tip {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #999;
}
.meta {
  display: block;
  margin-top: 8rpx;
  color: #666;
  font-size: 24rpx;
}
.item-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.item-body {
  flex: 1;
  min-width: 0;
}
.title {
  font-size: 28rpx;
  color: #333;
}
.amount {
  font-size: 32rpx;
  color: #e1251b;
  font-weight: 700;
}
.review-btn {
  flex-shrink: 0;
  border: 1rpx solid #e1251b;
  color: #e1251b;
  font-size: 24rpx;
  padding: 10rpx 20rpx;
  border-radius: 28rpx;
}
.reviewed {
  flex-shrink: 0;
  font-size: 22rpx;
  color: #999;
}
.actions {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  gap: 16rpx;
  padding: 16rpx 24rpx;
  padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
  background: #fff;
}
.btn {
  flex: 1;
  text-align: center;
  background: #e1251b;
  color: #fff;
  padding: 20rpx;
  border-radius: 40rpx;
}
.btn.ghost {
  background: #fff;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
</style>
