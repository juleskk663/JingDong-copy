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
    <view
      v-for="o in orders"
      :key="o.id"
      class="card"
      :class="{ refunded: isRefunded(o) }"
      @tap="goDetail(o.id)"
    >
      <view class="row">
        <text>订单 #{{ o.id }}</text>
        <text class="status" :class="statusClass(o)">{{ displayStatus(o) }}</text>
      </view>
      <view v-for="it in o.items" :key="it.id" class="item">
        {{ it.product_title }} x{{ it.quantity }}
      </view>
      <text class="amount" :class="{ muted: isRefunded(o) }">¥{{ o.total_amount }}</text>
    </view>
    <view v-if="!orders.length" class="empty">暂无订单</view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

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

const map = {
  pending_pay: '待付款',
  pending_ship: '待发货',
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
  if (isRefunding(o)) return '待退款'
  if (o.refund_status === 'closed') return '退款关闭'
  return statusText(o.status)
}

function statusClass(o) {
  if (isRefunded(o) || o.refund_status === 'closed') return 'gray'
  if (isRefunding(o)) return 'refunding'
  return ''
}

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  const params = { page: 1, page_size: 50 }
  if (status.value) params.status = status.value
  const res = await api.orderList(params)
  orders.value = res.data?.items || []
}

function switchStatus(v) {
  status.value = v
  load()
}

function goDetail(id) {
  uni.navigateTo({ url: `/pages/order/detail?id=${id}` })
}

onShow(load)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 40rpx;
}
.tabs {
  display: flex;
  background: #fff;
  padding: 16rpx;
  gap: 16rpx;
  overflow-x: auto;
  white-space: nowrap;
}
.tab {
  font-size: 26rpx;
  color: #666;
  flex-shrink: 0;
}
.tab.active {
  color: #e1251b;
  font-weight: 700;
}
.card {
  background: #fff;
  margin: 16rpx;
  border-radius: 12rpx;
  padding: 24rpx;
}
.card.refunded {
  color: #999;
}
.row {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12rpx;
}
.status {
  color: #e1251b;
}
.status.gray {
  color: #999;
}
.status.refunding {
  color: #c45c00;
}
.item {
  font-size: 24rpx;
  color: #666;
  margin-bottom: 6rpx;
}
.card.refunded .item {
  color: #bbb;
}
.amount {
  display: block;
  text-align: right;
  color: #e1251b;
  font-weight: 700;
  margin-top: 12rpx;
}
.amount.muted {
  color: #999;
  font-weight: 500;
}
.empty {
  text-align: center;
  color: #999;
  padding: 100rpx 0;
}
</style>
