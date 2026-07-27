<template>
  <view class="page">
    <view v-for="r in list" :key="r.id" class="card">
      <view class="row">
        <text>退款 #{{ r.id }} · 订单 #{{ r.order_id }}</text>
        <text class="status">{{ statusText(r.status) }}</text>
      </view>
      <text class="reason">{{ r.reason || '无原因说明' }}</text>
      <view v-if="r.status === 'pending'" class="btn" @tap="urge(r)">催办</view>
      <text v-if="r.urged_at" class="hint">已催办</text>
    </view>
    <view v-if="!list.length" class="empty">暂无退款单</view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const list = ref([])
const map = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已拒绝',
  returning: '寄回中',
  completed: '已完成',
  arbitrating: '仲裁中',
}

function statusText(s) {
  return map[s] || s
}

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  const res = await api.refundList()
  list.value = res.data?.items || []
}

async function urge(r) {
  await api.refundUrge(r.id)
  uni.showToast({ title: '已催办', icon: 'success' })
  load()
}

onShow(load)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 16rpx;
}
.card {
  background: #fff;
  border-radius: 12rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
}
.row {
  display: flex;
  justify-content: space-between;
}
.status {
  color: #e1251b;
}
.reason {
  display: block;
  margin-top: 12rpx;
  color: #666;
  font-size: 24rpx;
}
.btn {
  margin-top: 16rpx;
  display: inline-block;
  background: #e1251b;
  color: #fff;
  padding: 10rpx 28rpx;
  border-radius: 24rpx;
  font-size: 24rpx;
}
.hint {
  display: block;
  margin-top: 8rpx;
  color: #999;
  font-size: 22rpx;
}
.empty {
  text-align: center;
  color: #999;
  padding: 100rpx 0;
}
</style>
