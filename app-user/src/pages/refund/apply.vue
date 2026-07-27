<template>
  <view class="page">
    <view class="card">
      <text class="label">订单号 #{{ orderId }}</text>
      <textarea v-model="reason" class="textarea" placeholder="请填写退款原因" />
      <view class="btn" @tap="submit">提交申请</view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api } from '../../utils/request.js'

const orderId = ref(0)
const reason = ref('')

onLoad((q) => {
  orderId.value = Number(q.order_id)
})

async function submit() {
  await api.refundCreate({ order_id: orderId.value, reason: reason.value })
  uni.showToast({ title: '已提交', icon: 'success' })
  setTimeout(() => uni.redirectTo({ url: '/pages/refund/list' }), 400)
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
}
.card {
  background: #fff;
  border-radius: 12rpx;
  padding: 24rpx;
}
.label {
  font-size: 28rpx;
  margin-bottom: 16rpx;
  display: block;
}
.textarea {
  width: 100%;
  min-height: 200rpx;
  background: #f5f5f5;
  padding: 16rpx;
  border-radius: 8rpx;
  box-sizing: border-box;
}
.btn {
  margin-top: 24rpx;
  background: #e1251b;
  color: #fff;
  text-align: center;
  padding: 20rpx;
  border-radius: 40rpx;
}
</style>
