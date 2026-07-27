<template>
  <view class="page" v-if="order">
    <view class="card">
      <text class="status">{{ statusText(order.status) }}</text>
      <text class="meta">订单号 #{{ order.id }}</text>
      <text class="meta">地址：{{ order.address }}</text>
    </view>
    <view class="card" v-for="it in order.items" :key="it.id">
      <text class="title">{{ it.product_title }}</text>
      <text class="meta">x{{ it.quantity }} · ¥{{ it.price }}</text>
    </view>
    <view class="card">
      <text class="amount">合计 ¥{{ order.total_amount }}</text>
    </view>
    <view class="actions">
      <view v-if="order.status === 'pending_pay'" class="btn" @tap="pay">模拟支付</view>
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
import { onLoad } from '@dcloudio/uni-app'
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

function statusText(s) {
  return map[s] || s
}

async function load() {
  const res = await api.orderDetail(orderId)
  order.value = res.data
}

async function pay() {
  await api.orderPay(orderId)
  uni.showToast({ title: '支付成功', icon: 'success' })
  load()
}

async function confirm() {
  await api.orderConfirm(orderId)
  uni.showToast({ title: '已确认收货', icon: 'success' })
  load()
}

function goRefund() {
  uni.navigateTo({ url: `/pages/refund/apply?order_id=${orderId}` })
}

onLoad((q) => {
  orderId = Number(q.id)
  load()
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
.meta {
  display: block;
  margin-top: 8rpx;
  color: #666;
  font-size: 24rpx;
}
.title {
  font-size: 28rpx;
}
.amount {
  font-size: 32rpx;
  color: #e1251b;
  font-weight: 700;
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
