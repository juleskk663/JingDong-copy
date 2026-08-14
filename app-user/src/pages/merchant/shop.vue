<template>
  <view class="page" v-if="shop">
    <view class="shop-card">
      <view class="shop-top">
        <view class="shop-avatar">{{ shopLetter }}</view>
        <view class="shop-info">
          <text class="shop-name">{{ shop.shop_name }}</text>
          <view v-if="shop.is_new_shop" class="new-tag">新店</view>
          <text v-else class="review-n">共 {{ shop.review_count }} 条评价</text>
        </view>
        <view class="cs-btn" @tap="goCs">客服</view>
      </view>

      <view v-if="!shop.is_new_shop" class="scores">
        <view class="score-item">
          <text class="score-num">{{ shop.score_overall }}</text>
          <text class="score-label">评价</text>
        </view>
        <view class="score-item">
          <text class="score-num">{{ shop.score_logistics }}</text>
          <text class="score-label">物流</text>
        </view>
        <view class="score-item">
          <text class="score-num">{{ shop.score_aftersale }}</text>
          <text class="score-label">售后</text>
        </view>
        <view class="score-item">
          <text class="score-num">{{ shop.score_consult }}</text>
          <text class="score-label">咨询</text>
        </view>
      </view>
      <view v-else class="new-hint">暂无分数</view>
    </view>

    <view class="section">
      <text class="sec-title">热销推荐</text>
      <view class="grid">
        <view v-for="p in hot" :key="'h' + p.id" class="grid-item" @tap="goProduct(p.id)">
          <view class="cover" />
          <text class="ptitle">{{ p.title }}</text>
          <text class="pprice">¥{{ p.price }}</text>
          <text class="psold">已售 {{ p.sold }}</text>
        </view>
        <view v-if="!hot.length" class="empty-tip">暂无商品</view>
      </view>
    </view>

    <view class="section">
      <text class="sec-title">新品上新</text>
      <view class="grid">
        <view v-for="p in news" :key="'n' + p.id" class="grid-item" @tap="goProduct(p.id)">
          <view class="cover" />
          <text class="ptitle">{{ p.title }}</text>
          <text class="pprice">¥{{ p.price }}</text>
        </view>
        <view v-if="!news.length" class="empty-tip">暂无商品</view>
      </view>
    </view>

    <view class="section">
      <text class="sec-title">全部商品（{{ total }}）</text>
      <view
        v-for="p in items"
        :key="p.id"
        class="row"
        @tap="goProduct(p.id)"
      >
        <view class="row-cover" />
        <view class="row-body">
          <text class="ptitle">{{ p.title }}</text>
          <text class="pprice">¥{{ p.price }}</text>
          <text class="psold">已售 {{ p.sold }}</text>
        </view>
      </view>
      <view v-if="!items.length" class="empty-tip">暂无商品</view>
    </view>
  </view>
  <view v-else class="loading">加载中...</view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const shop = ref(null)
const hot = ref([])
const news = ref([])
const items = ref([])
const total = ref(0)
let merchantId = 0

const shopLetter = computed(() => {
  const n = shop.value?.shop_name || '?'
  return String(n).charAt(0)
})

async function load(id) {
  if (!id) return
  merchantId = id
  try {
    const [mRes, pRes] = await Promise.all([
      api.merchantDetail(id),
      api.merchantProducts(id, { page: 1, page_size: 50 }),
    ])
    shop.value = mRes.data
    hot.value = pRes.data.hot || []
    news.value = pRes.data.new || []
    items.value = pRes.data.items || []
    total.value = pRes.data.total || 0
    uni.setNavigationBarTitle({ title: mRes.data.shop_name || '店铺' })
  } catch (e) {
    // toast handled in request
  }
}

function goProduct(id) {
  uni.navigateTo({ url: `/pages/product/detail?id=${id}` })
}

function goCs() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  if (!merchantId) return
  uni.navigateTo({ url: `/pages/msg/chat?merchant_id=${merchantId}` })
}

onLoad((q) => {
  load(Number(q.id))
})

onShow(() => {
  if (merchantId) load(merchantId)
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 40rpx;
}
.shop-card {
  background: #fff;
  margin: 16rpx;
  border-radius: 16rpx;
  padding: 28rpx;
}
.shop-top {
  display: flex;
  align-items: center;
  gap: 20rpx;
}
.shop-info {
  flex: 1;
  min-width: 0;
}
.cs-btn {
  flex-shrink: 0;
  border: 1rpx solid #e1251b;
  color: #e1251b;
  font-size: 24rpx;
  padding: 10rpx 22rpx;
  border-radius: 28rpx;
}
.shop-avatar {
  width: 96rpx;
  height: 96rpx;
  border-radius: 16rpx;
  background: #e1251b;
  color: #fff;
  font-size: 40rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
}
.shop-name {
  font-size: 32rpx;
  font-weight: 700;
  color: #222;
  display: block;
}
.new-tag {
  display: inline-block;
  margin-top: 10rpx;
  background: #fff5f4;
  color: #e1251b;
  border: 1rpx solid #e1251b;
  border-radius: 8rpx;
  padding: 4rpx 14rpx;
  font-size: 22rpx;
}
.review-n {
  display: block;
  margin-top: 8rpx;
  color: #999;
  font-size: 22rpx;
}
.scores {
  display: flex;
  margin-top: 28rpx;
  padding-top: 24rpx;
  border-top: 1rpx solid #f0f0f0;
}
.score-item {
  flex: 1;
  text-align: center;
}
.score-num {
  display: block;
  font-size: 36rpx;
  font-weight: 700;
  color: #e1251b;
}
.score-label {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: #999;
}
.new-hint {
  margin-top: 20rpx;
  font-size: 24rpx;
  color: #999;
  text-align: center;
}
.section {
  background: #fff;
  margin: 16rpx;
  border-radius: 16rpx;
  padding: 24rpx;
}
.sec-title {
  font-size: 30rpx;
  font-weight: 700;
  color: #222;
  display: block;
  margin-bottom: 20rpx;
}
.grid {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}
.grid-item {
  width: calc((100% - 32rpx) / 3);
}
.cover,
.row-cover {
  background: #ececec;
  border-radius: 8rpx;
}
.cover {
  width: 100%;
  height: 180rpx;
}
.ptitle {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pprice {
  display: block;
  color: #e1251b;
  font-size: 24rpx;
  font-weight: 600;
  margin-top: 4rpx;
}
.psold {
  display: block;
  color: #bbb;
  font-size: 20rpx;
  margin-top: 2rpx;
}
.row {
  display: flex;
  gap: 16rpx;
  padding: 16rpx 0;
  border-bottom: 1rpx solid #f5f5f5;
}
.row-cover {
  width: 140rpx;
  height: 140rpx;
  flex-shrink: 0;
}
.row-body {
  flex: 1;
  min-width: 0;
}
.empty-tip,
.loading {
  text-align: center;
  color: #bbb;
  padding: 40rpx 0;
  font-size: 24rpx;
  width: 100%;
}
</style>
