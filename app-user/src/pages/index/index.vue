<template>
  <view class="page">
    <view class="header" :style="{ paddingTop: statusBarHeight + 'px' }">
      <view class="search-row">
        <view class="search-bar" @tap="goSearch">
          <text class="search-placeholder">搜索商品</text>
          <view class="search-btn">搜索</view>
        </view>
      </view>
    </view>

    <view class="content" :style="{ paddingTop: headerPad + 'px' }">
      <swiper
        v-if="activities.length"
        class="act-swiper"
        circular
        autoplay
        :interval="4000"
        indicator-dots
        indicator-color="rgba(255,255,255,0.45)"
        indicator-active-color="#fff"
      >
        <swiper-item
          v-for="a in activities"
          :key="a.id"
          class="act-item"
          @tap="goActivity(a.id)"
        >
          <image
            v-if="a.cover_url"
            class="act-img"
            :src="fileUrl(a.cover_url)"
            mode="aspectFill"
          />
          <view v-else class="act-fallback" :class="a.theme || 'signin'">
            <text class="act-kicker">限时活动</text>
            <text class="act-title">{{ a.title }}</text>
            <text class="act-sub">{{ a.subtitle }}</text>
          </view>
        </swiper-item>
      </swiper>

      <view class="section-title">为你推荐</view>
      <view
        v-for="item in products"
        :key="item.id"
        class="product-item"
        @tap="goDetail(item.id)"
      >
        <view class="product-img placeholder"></view>
        <view class="product-info">
          <text class="product-title">{{ item.title }}</text>
          <text class="product-desc">{{ item.desc || item.shop_name }}</text>
          <view class="product-bottom">
            <text class="product-price">¥{{ item.price }}</text>
            <view class="buy-btn" @tap.stop="goDetail(item.id)">抢</view>
          </view>
        </view>
      </view>
      <view v-if="!products.length" class="empty">暂无商品，请确认后端已启动</view>
    </view>

    <TabBar current="home" />
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, fileUrl } from '../../utils/request.js'

const statusBarHeight = ref(0)
const headerPad = ref(60)
const products = ref([])
const activities = ref([])

function goSearch() {
  uni.navigateTo({ url: '/pages/search/index' })
}

function goActivity(id) {
  uni.navigateTo({ url: `/pages/activity/detail?id=${id}` })
}

async function loadActivities() {
  try {
    const res = await api.activities()
    activities.value = res.data || []
  } catch (e) {
    activities.value = []
  }
}

function goDetail(id) {
  uni.navigateTo({
    url: `/pages/product/detail?id=${id}`,
    fail: () => {
      uni.reLaunch({ url: `/pages/product/detail?id=${id}` })
    },
  })
}

async function loadProducts() {
  try {
    const res = await api.productsRecommend({ page_size: 20 })
    products.value = res.data?.items || []
  } catch (e) {
    products.value = []
  }
}

onMounted(() => {
  try {
    const info = uni.getSystemInfoSync()
    statusBarHeight.value = info.statusBarHeight || 0
    headerPad.value = statusBarHeight.value + 56
  } catch (e) {
    statusBarHeight.value = 0
  }
  loadActivities()
  loadProducts()
})

onShow(() => {
  loadActivities()
  loadProducts()
})
</script>

<style lang="scss" scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: calc(120rpx + env(safe-area-inset-bottom));
}
.header {
  position: sticky;
  top: 0;
  z-index: 20;
  background: #e1251b;
}
.search-row {
  padding: 12rpx 24rpx 16rpx;
}
.search-bar {
  display: flex;
  align-items: center;
  background: #fff;
  border-radius: 32rpx;
  padding: 0 8rpx 0 20rpx;
  height: 64rpx;
}
.search-placeholder {
  flex: 1;
  font-size: 26rpx;
  color: #bbb;
}
.search-btn {
  background: #e1251b;
  color: #fff;
  font-size: 24rpx;
  padding: 10rpx 22rpx;
  border-radius: 28rpx;
}
.content {
  padding: 16rpx;
}
.act-swiper {
  height: 280rpx;
  margin-bottom: 20rpx;
  border-radius: 16rpx;
  overflow: hidden;
}
.act-item,
.act-img {
  width: 100%;
  height: 280rpx;
}
.act-fallback {
  height: 280rpx;
  padding: 40rpx 36rpx;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.act-fallback.signin {
  background: linear-gradient(135deg, #e1251b, #ff6a3d);
}
.act-fallback.newuser {
  background: linear-gradient(135deg, #ff7a18, #ffb347);
}
.act-fallback.hot {
  background: linear-gradient(135deg, #c41a16, #ff4d4f);
}
.act-kicker {
  font-size: 22rpx;
  color: rgba(255, 255, 255, 0.85);
}
.act-title {
  margin-top: 8rpx;
  font-size: 40rpx;
  font-weight: 800;
  color: #fff;
}
.act-sub {
  margin-top: 10rpx;
  font-size: 24rpx;
  color: #ffe9a8;
}
.section-title {
  font-size: 30rpx;
  font-weight: 700;
  margin-bottom: 16rpx;
}
.product-item {
  display: flex;
  gap: 16rpx;
  background: #fff;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 16rpx;
}
.product-img {
  width: 180rpx;
  height: 180rpx;
  border-radius: 8rpx;
  flex-shrink: 0;
}
.placeholder {
  background: #ececec;
}
.product-info {
  flex: 1;
  min-width: 0;
}
.product-title {
  font-size: 28rpx;
  color: #333;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.product-desc {
  display: block;
  font-size: 22rpx;
  color: #999;
  margin-top: 8rpx;
}
.product-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16rpx;
}
.product-price {
  color: #e1251b;
  font-size: 32rpx;
  font-weight: 700;
}
.buy-btn {
  background: #e1251b;
  color: #fff;
  width: 56rpx;
  height: 56rpx;
  border-radius: 10rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.empty {
  text-align: center;
  color: #999;
  padding: 80rpx 0;
}
</style>
