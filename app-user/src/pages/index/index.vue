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
      <view class="kingkong card">
        <view
          v-for="c in catEntries"
          :key="c.id"
          class="kk-item"
          @tap="goCategory(c.id)"
        >
          <view class="kk-icon" :style="{ background: c.bg }">
            <text class="kk-letter">{{ c.name.slice(0, 1) }}</text>
          </view>
          <text class="kk-name">{{ c.name }}</text>
        </view>
      </view>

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

      <view class="section-title">
        <view class="bar"></view>
        <text>为你推荐</text>
      </view>

      <view class="grid">
        <view
          v-for="item in products"
          :key="item.id"
          class="product-card"
          @tap="goDetail(item.id)"
        >
          <image
            v-if="item.cover_url"
            class="product-img"
            :src="fileUrl(item.cover_url)"
            mode="aspectFill"
            lazy-load
          />
          <view v-else class="product-img placeholder"></view>
          <view class="product-body">
            <view class="title-row">
              <text v-if="isSelf(item)" class="tag-self">自营</text>
              <text class="product-title">{{ item.title }}</text>
            </view>
            <text class="product-desc">{{ item.desc || item.shop_name }}</text>
            <view class="product-bottom">
              <view class="price-row">
                <text class="price-sym">¥</text>
                <text class="price-int">{{ splitPrice(item.price).int }}</text>
                <text class="price-dec">{{ splitPrice(item.price).dec }}</text>
              </view>
              <text class="sold">{{ item.province || '' }} · 已售{{ item.sold || 0 }}</text>
            </view>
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
const catEntries = ref([])

const KK_COLORS = [
  'linear-gradient(135deg,#ff6034,#e1251b)',
  'linear-gradient(135deg,#41b0ff,#1e6fe8)',
  'linear-gradient(135deg,#ff7bb0,#e6399b)',
  'linear-gradient(135deg,#5ee0c0,#12a484)',
  'linear-gradient(135deg,#ffc233,#ff8c00)',
]

function isSelf(item) {
  return (item.shop_name || '').includes('京东自营')
}

function splitPrice(p) {
  const s = String(p || '0')
  const dot = s.indexOf('.')
  if (dot < 0) return { int: s, dec: '' }
  return { int: s.slice(0, dot), dec: s.slice(dot) }
}

function goSearch() {
  uni.navigateTo({ url: '/pages/search/index' })
}

function goActivity(id) {
  uni.navigateTo({ url: `/pages/activity/detail?id=${id}` })
}

function goCategory(id) {
  if (id) uni.setStorageSync('jump_cat_id', id)
  uni.switchTab({ url: '/pages/category/index' })
}

function goDetail(id) {
  uni.navigateTo({
    url: `/pages/product/detail?id=${id}`,
    fail: () => {
      uni.reLaunch({ url: `/pages/product/detail?id=${id}` })
    },
  })
}

async function loadActivities() {
  try {
    const res = await api.activities()
    activities.value = res.data || []
  } catch (e) {
    activities.value = []
  }
}

async function loadProducts() {
  try {
    const res = await api.productsRecommend({ page_size: 20 })
    products.value = res.data?.items || []
  } catch (e) {
    products.value = []
  }
}

async function loadCats() {
  try {
    const res = await api.categories()
    const cats = (res.data || []).filter((c) => c.name !== '推荐').slice(0, 5)
    catEntries.value = cats.map((c, i) => ({ ...c, bg: KK_COLORS[i % KK_COLORS.length] }))
  } catch (e) {
    catEntries.value = []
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
  loadCats()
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
  background: #f4f4f4;
  padding-bottom: calc(120rpx + env(safe-area-inset-bottom));
}
.header {
  position: sticky;
  top: 0;
  z-index: 20;
  background: linear-gradient(180deg, #e1251b, #ff4f3f);
}
.search-row {
  padding: 12rpx 24rpx 20rpx;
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
  background: linear-gradient(90deg, #ff6034, #e1251b);
  color: #fff;
  font-size: 24rpx;
  padding: 10rpx 24rpx;
  border-radius: 28rpx;
}
.content {
  padding: 16rpx;
  margin-top: -8rpx;
}
.card {
  background: #fff;
  border-radius: 16rpx;
}
.kingkong {
  display: flex;
  padding: 24rpx 8rpx;
}
.kk-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10rpx;
}
.kk-icon {
  width: 88rpx;
  height: 88rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4rpx 10rpx rgba(0, 0, 0, 0.08);
}
.kk-letter {
  color: #fff;
  font-size: 34rpx;
  font-weight: 700;
}
.kk-name {
  font-size: 24rpx;
  color: #333;
}
.act-swiper {
  height: 280rpx;
  margin-top: 16rpx;
  margin-bottom: 8rpx;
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
  display: flex;
  align-items: center;
  gap: 12rpx;
  font-size: 32rpx;
  font-weight: 700;
  margin: 28rpx 4rpx 16rpx;
}
.bar {
  width: 8rpx;
  height: 32rpx;
  border-radius: 4rpx;
  background: #e1251b;
}
.grid {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}
.product-card {
  width: calc(50% - 8rpx);
  background: #fff;
  border-radius: 16rpx;
  overflow: hidden;
}
.product-img {
  width: 100%;
  height: 340rpx;
}
.placeholder {
  background: #ececec;
}
.product-body {
  padding: 16rpx 20rpx 20rpx;
}
.title-row {
  display: flex;
  align-items: flex-start;
  gap: 8rpx;
}
.tag-self {
  flex-shrink: 0;
  margin-top: 4rpx;
  background: #e1251b;
  color: #fff;
  font-size: 20rpx;
  padding: 2rpx 10rpx;
  border-radius: 6rpx;
}
.product-title {
  flex: 1;
  font-size: 26rpx;
  color: #333;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  line-height: 1.4;
}
.product-desc {
  display: block;
  font-size: 22rpx;
  color: #999;
  margin-top: 8rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.product-bottom {
  margin-top: 12rpx;
}
.price-row {
  display: flex;
  align-items: baseline;
  color: #e1251b;
}
.price-sym {
  font-size: 22rpx;
  font-weight: 700;
}
.price-int {
  font-size: 38rpx;
  font-weight: 700;
}
.price-dec {
  font-size: 22rpx;
  font-weight: 700;
}
.sold {
  display: block;
  font-size: 20rpx;
  color: #aaa;
  margin-top: 6rpx;
}
.empty {
  text-align: center;
  color: #999;
  padding: 80rpx 0;
}
</style>
