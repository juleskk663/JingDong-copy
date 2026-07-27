<template>
  <view class="page">
    <view class="profile-card">
      <view class="row">
        <view class="avatar" :style="avatarStyle(user.avatar)">
          <text class="avatar-letter">{{ avatarLetter(user) }}</text>
        </view>
        <view class="info">
          <text class="name">{{ user.nickname || user.username || '加载中' }}</text>
          <view class="uid-row" @tap="copyUid">
            <text class="uid">账号 {{ user.username || '-' }}</text>
            <text class="copy">复制</text>
          </view>
          <view class="badges">
            <view class="badge">
              <text class="badge-text">已加入{{ stats.joined_days || 0 }}天</text>
            </view>
            <view class="badge">
              <text class="badge-text">已购 {{ stats.order_count || 0 }} 单</text>
            </view>
          </view>
        </view>
        <view class="edit-btn" @tap="goEdit">编辑</view>
      </view>
    </view>

    <view class="stats-card">
      <view class="stat-col">
        <view class="stat-head">
          <text class="stat-label">本月消费</text>
        </view>
        <text class="stat-amount">{{ formatMoney(stats.month_amount) }} <text class="yuan">元</text></text>
        <text class="stat-sub">已支付订单合计</text>
        <view class="stat-link" @tap="goOrders">查看订单明细</view>
      </view>
      <view class="divider" />
      <view class="stat-col">
        <view class="stat-head">
          <text class="stat-label">年度消费</text>
        </view>
        <text class="stat-amount">{{ formatMoney(stats.year_amount) }} <text class="yuan">元</text></text>
        <text class="stat-sub">本年累计支出</text>
        <text class="stat-save">加入平台 {{ stats.joined_days || 0 }} 天</text>
      </view>
    </view>

    <view class="menu-card">
      <view class="cell" @tap="goEdit">
        <text class="cell-label">个人信息</text>
        <text class="cell-value">去编辑 ›</text>
      </view>
      <view class="cell" @tap="goAddress">
        <text class="cell-label">收货地址</text>
        <text class="cell-value">管理 ›</text>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken, getUser, setAuth } from '../../utils/request.js'
import { avatarStyle, avatarLetter, formatMoney } from '../../utils/user.js'

const user = ref(getUser() || {})
const stats = ref({
  month_amount: 0,
  year_amount: 0,
  joined_days: 0,
  order_count: 0,
})

async function refresh() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  try {
    const [meRes, stRes] = await Promise.all([api.me(), api.myStats()])
    user.value = meRes.data
    setAuth(getToken(), meRes.data)
    stats.value = stRes.data || stats.value
  } catch (e) {
    // handled
  }
}

function goEdit() {
  uni.navigateTo({ url: '/pages/user/edit' })
}

function goAddress() {
  uni.navigateTo({ url: '/pages/address/list' })
}

function goOrders() {
  uni.navigateTo({ url: '/pages/order/list' })
}

function copyUid() {
  if (!user.value.username) return
  uni.setClipboardData({
    data: user.value.username,
    success: () => uni.showToast({ title: '已复制账号', icon: 'none' }),
  })
}

onShow(refresh)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
  box-sizing: border-box;
}
.profile-card,
.stats-card,
.menu-card {
  background: #fff;
  border-radius: 20rpx;
  margin-bottom: 20rpx;
}
.profile-card {
  padding: 32rpx;
}
.row {
  display: flex;
  align-items: flex-start;
}
.avatar {
  width: 112rpx;
  height: 112rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.avatar-letter {
  color: #fff;
  font-size: 44rpx;
  font-weight: 700;
}
.info {
  flex: 1;
  margin-left: 24rpx;
  min-width: 0;
}
.name {
  font-size: 36rpx;
  font-weight: 700;
  color: #222;
  display: block;
}
.uid-row {
  display: flex;
  align-items: center;
  margin-top: 8rpx;
}
.uid {
  font-size: 24rpx;
  color: #999;
}
.copy {
  margin-left: 12rpx;
  font-size: 22rpx;
  color: #666;
  background: #f3f3f3;
  padding: 2rpx 12rpx;
  border-radius: 8rpx;
}
.badges {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-top: 16rpx;
}
.badge {
  border: 1rpx solid #e8e8e8;
  border-radius: 24rpx;
  padding: 6rpx 16rpx;
  background: #fafafa;
}
.badge-text {
  font-size: 22rpx;
  color: #666;
}
.edit-btn {
  border: 1rpx solid #ddd;
  border-radius: 28rpx;
  padding: 8rpx 24rpx;
  font-size: 24rpx;
  color: #333;
  margin-top: 8rpx;
}
.stats-card {
  display: flex;
  padding: 28rpx 16rpx;
}
.stat-col {
  flex: 1;
  padding: 0 16rpx;
}
.divider {
  width: 1rpx;
  background: #eee;
  align-self: stretch;
}
.stat-head {
  margin-bottom: 16rpx;
}
.stat-label {
  font-size: 26rpx;
  color: #666;
}
.stat-amount {
  font-size: 40rpx;
  font-weight: 700;
  color: #222;
  display: block;
}
.yuan {
  font-size: 24rpx;
  font-weight: 500;
}
.stat-sub {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
  color: #999;
}
.stat-link {
  margin-top: 20rpx;
  border: 1rpx solid #e5e5e5;
  border-radius: 28rpx;
  text-align: center;
  padding: 12rpx 8rpx;
  font-size: 22rpx;
  color: #333;
}
.stat-save {
  display: block;
  margin-top: 28rpx;
  font-size: 22rpx;
  color: #999;
}
.cell {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 32rpx 28rpx;
  border-bottom: 1rpx solid #f0f0f0;
}
.cell:last-child {
  border-bottom: none;
}
.cell-label {
  font-size: 28rpx;
  color: #333;
}
.cell-value {
  font-size: 26rpx;
  color: #999;
}
</style>
