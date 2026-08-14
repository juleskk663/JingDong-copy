<template>
  <view class="page">
    <view v-for="r in list" :key="r.id" class="card">
      <view class="row">
        <text>退款 #{{ r.id }} · 订单 #{{ r.order_id }}</text>
        <text class="status">{{ statusText(r.status) }}</text>
      </view>
      <text class="reason">申请原因：{{ r.reason || '无' }}</text>
      <text v-if="r.reject_reason" class="reason reject">拒绝理由：{{ r.reject_reason }}</text>
      <text v-if="r.return_tracking" class="reason">寄回单号：{{ r.return_tracking }}</text>
      <text class="hint tip">{{ statusTip(r.status) }}</text>

      <view v-if="r.status === 'approved'" class="return-box">
        <input
          v-model="trackingMap[r.id]"
          class="input"
          maxlength="100"
          placeholder="请输入寄回快递单号"
          placeholder-class="ph"
        />
        <view class="btn" @tap="doReturn(r)">确认寄回</view>
      </view>

      <view class="ops">
        <view v-if="r.status === 'pending'" class="btn" @tap="urge(r)">催办</view>
        <view v-if="r.status === 'rejected'" class="btn ghost" @tap="arbitrate(r)">申请客服介入</view>
      </view>
      <text v-if="r.urged_at && r.status === 'pending'" class="hint">已催办 {{ formatTime(r.urged_at) }}</text>
    </view>
    <view v-if="!list.length" class="empty">暂无退款单</view>
  </view>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const list = ref([])
const trackingMap = reactive({})

const map = {
  pending: '待商家审核',
  approved: '已通过，待寄回',
  rejected: '商家已拒绝',
  returning: '寄回中，待商家确认',
  completed: '退款完成',
  arbitrating: '客服仲裁中',
  closed: '平台维持商家决定',
}

const tips = {
  pending: '商家审核中，超过 48 小时未处理将自动通过',
  approved: '请寄回商品并填写物流单号，商家确认后完成退款',
  rejected: '可申请平台客服介入',
  returning: '商品寄回中，等待商家确认收货后退款',
  completed: '退款已完成',
  arbitrating: '已提交客服，请等待平台处理',
  closed: '客服已裁决，维持商家拒绝，退款已关闭',
}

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

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  try {
    const res = await api.refundList()
    list.value = res.data?.items || []
    for (const r of list.value) {
      if (trackingMap[r.id] === undefined) trackingMap[r.id] = ''
    }
  } catch (e) {
    list.value = []
  }
}

async function urge(r) {
  try {
    await api.refundUrge(r.id)
    uni.showToast({ title: '已催办商家', icon: 'success' })
    load()
  } catch (e) {
    // handled
  }
}

async function doReturn(r) {
  const tracking = String(trackingMap[r.id] || '').trim()
  if (!tracking) {
    uni.showToast({ title: '请填写物流单号', icon: 'none' })
    return
  }
  try {
    await api.refundReturn(r.id, { tracking })
    uni.showToast({ title: '已提交寄回信息', icon: 'success' })
    trackingMap[r.id] = ''
    load()
  } catch (e) {
    // handled
  }
}

function arbitrate(r) {
  uni.showModal({
    title: '申请客服介入',
    content: '确认将此退款提交平台客服仲裁？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await api.refundArbitrate(r.id)
        uni.showToast({ title: '已申请客服介入', icon: 'success' })
        load()
      } catch (e) {
        // handled
      }
    },
  })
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
  gap: 16rpx;
}
.status {
  color: #e1251b;
  flex-shrink: 0;
  font-size: 24rpx;
}
.reason {
  display: block;
  margin-top: 12rpx;
  color: #666;
  font-size: 24rpx;
  line-height: 1.5;
}
.reason.reject {
  color: #c45c00;
}
.return-box {
  margin-top: 16rpx;
  display: flex;
  gap: 12rpx;
  align-items: center;
}
.input {
  flex: 1;
  height: 64rpx;
  line-height: 64rpx;
  background: #f7f7f7;
  border-radius: 8rpx;
  padding: 0 16rpx;
  font-size: 24rpx;
  color: #222;
}
.ph {
  color: #bbb;
}
.ops {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  margin-top: 16rpx;
}
.btn {
  display: inline-block;
  background: #e1251b;
  color: #fff;
  padding: 10rpx 28rpx;
  border-radius: 24rpx;
  font-size: 24rpx;
  flex-shrink: 0;
}
.btn.ghost {
  background: #fff;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
.hint {
  display: block;
  margin-top: 8rpx;
  color: #999;
  font-size: 22rpx;
}
.hint.tip {
  margin-top: 12rpx;
  color: #888;
}
.empty {
  text-align: center;
  color: #999;
  padding: 100rpx 0;
}
</style>
