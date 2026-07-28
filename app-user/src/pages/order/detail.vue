<template>
  <view class="page" v-if="order">
    <view class="card">
      <text class="status">{{ statusText(order.status) }}</text>
      <text class="tip">{{ statusTip(order.status) }}</text>
      <text class="meta">订单号 #{{ order.id }}</text>
      <text class="meta">地址：{{ order.address }}</text>
      <text v-if="order.paid_at" class="meta">支付时间：{{ formatTime(order.paid_at) }}</text>
    </view>
    <view class="card" v-for="it in order.items" :key="it.id">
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
        <text v-else-if="it.reviewed" class="reviewed">已评价</text>
      </view>
    </view>
    <view class="card">
      <text class="amount">合计 ¥{{ order.total_amount }}</text>
    </view>
    <view class="actions">
      <view v-if="order.status === 'pending_pay'" class="btn" @tap="pay">去支付</view>
      <view v-if="order.status === 'pending_receive'" class="btn" @tap="confirm">确认收货</view>
      <view
        v-if="['pending_receive', 'completed', 'pending_ship'].includes(order.status)"
        class="btn ghost"
        @tap="goRefund"
      >申请退款</view>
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

function statusText(s) {
  return map[s] || s
}

function statusTip(s) {
  return tips[s] || ''
}

function formatTime(v) {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(0, 19)
}

function canReviewItem(it) {
  return order.value && reviewable.includes(order.value.status) && !it.reviewed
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

function goReview(productId) {
  uni.navigateTo({ url: `/pages/product/review?id=${productId}` })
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
