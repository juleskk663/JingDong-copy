<template>
  <view class="page">
    <template v-if="product">
      <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
        <view class="nav-inner">
          <view class="nav-back" @tap="goBack">‹</view>
          <text class="nav-title">商品详情</text>
        </view>
      </view>

      <view class="body" :style="{ paddingTop: navHeight + 'px' }">
        <view class="cover placeholder">
          <text class="ph">暂无更多内容</text>
        </view>

        <view class="card">
          <text class="price">¥{{ product.price }}</text>
          <text v-if="product.original_price" class="origin">¥{{ product.original_price }}</text>
          <text class="title">{{ product.title }}</text>
          <text class="desc">{{ product.desc || '暂无更多内容' }}</text>
          <text class="shop">店铺：{{ product.shop_name || '暂无更多内容' }}</text>
        </view>

        <view class="card">
          <text class="block-title">商品介绍</text>
          <view class="ph-block">暂无更多内容</view>
          <view class="ph-block">暂无更多内容</view>
        </view>

        <view class="card">
          <text class="block-title">店铺其他商品</text>
          <view
            v-for="p in others"
            :key="p.id"
            class="other"
            @tap="reload(p.id)"
          >
            <view class="other-img placeholder"></view>
            <view class="other-info">
              <text class="other-title">{{ p.title }}</text>
              <text class="other-price">¥{{ p.price }}</text>
            </view>
          </view>
          <view v-if="!others.length" class="ph-block">暂无更多内容</view>
        </view>
      </view>

      <view class="bottom">
        <view class="btn ghost" @tap="addCart">加入购物车</view>
        <view class="btn" @tap="buyNow">立即购买</view>
      </view>
    </template>
    <view v-else class="empty">商品不存在</view>
  </view>
</template>

<script setup>
import { ref, onMounted, nextTick } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const statusBarHeight = ref(20)
const navHeight = ref(88)
const product = ref(null)
const others = ref([])
let productId = 0

function goBack() {
  uni.navigateBack({
    fail: () => uni.reLaunch({ url: '/pages/index/index' }),
  })
}

function ensureLogin() {
  if (getToken()) return true
  uni.navigateTo({ url: '/pages/auth/login' })
  return false
}

async function load(id) {
  productId = id
  const res = await api.productDetail(id)
  product.value = res.data
  const list = await api.products({ page: 1, page_size: 6 })
  others.value = (list.data?.items || []).filter((p) => p.id !== id).slice(0, 4)
}

function reload(id) {
  uni.redirectTo({ url: `/pages/product/detail?id=${id}` })
}

async function addCart() {
  if (!ensureLogin()) return
  await api.cartAdd({ product_id: productId, quantity: 1 })
  uni.showToast({ title: '已加入购物车', icon: 'success' })
}

function buyNow() {
  if (!ensureLogin()) return
  uni.navigateTo({
    url: `/pages/order/confirm?product_id=${productId}&quantity=1`,
  })
}

onLoad((q) => {
  load(Number(q.id))
})

onMounted(() => {
  const info = uni.getSystemInfoSync()
  statusBarHeight.value = info.statusBarHeight || 20
  nextTick(() => {
    uni.createSelectorQuery()
      .select('.nav')
      .boundingClientRect((rect) => {
        if (rect?.height) navHeight.value = rect.height
      })
      .exec()
  })
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 140rpx;
}
.nav {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  background: #fff;
  z-index: 20;
}
.nav-inner {
  display: flex;
  align-items: center;
  padding: 12rpx 20rpx;
  gap: 12rpx;
}
.nav-back {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: #f0f0f0;
  text-align: center;
  line-height: 52rpx;
  font-size: 40rpx;
}
.nav-title {
  font-size: 30rpx;
  font-weight: 600;
}
.cover {
  height: 560rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.placeholder {
  background: #ececec;
}
.ph {
  color: #bbb;
}
.card {
  background: #fff;
  margin: 16rpx;
  border-radius: 12rpx;
  padding: 24rpx;
}
.price {
  color: #e1251b;
  font-size: 40rpx;
  font-weight: 700;
}
.origin {
  margin-left: 12rpx;
  color: #bbb;
  text-decoration: line-through;
  font-size: 24rpx;
}
.title {
  display: block;
  margin-top: 12rpx;
  font-size: 30rpx;
  font-weight: 600;
}
.desc,
.shop {
  display: block;
  margin-top: 8rpx;
  color: #999;
  font-size: 24rpx;
}
.block-title {
  font-size: 28rpx;
  font-weight: 700;
  margin-bottom: 12rpx;
  display: block;
}
.ph-block {
  background: #f8f8f8;
  color: #bbb;
  text-align: center;
  padding: 48rpx 0;
  border-radius: 8rpx;
  margin-bottom: 12rpx;
}
.other {
  display: flex;
  gap: 12rpx;
  padding: 12rpx 0;
  border-bottom: 1rpx solid #f0f0f0;
}
.other-img {
  width: 100rpx;
  height: 100rpx;
  border-radius: 8rpx;
}
.other-title {
  font-size: 24rpx;
  color: #333;
}
.other-price {
  display: block;
  color: #e1251b;
  margin-top: 8rpx;
}
.bottom {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  gap: 16rpx;
  background: #fff;
  padding: 16rpx 24rpx;
  padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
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
  background: #ff9500;
}
.empty {
  text-align: center;
  padding: 200rpx 0;
  color: #999;
}
</style>
