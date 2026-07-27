<template>
  <view class="page">
    <view class="header" :style="{ paddingTop: statusBarHeight + 'px' }">
      <view class="search-row">
        <view class="search-bar">
          <input
            v-model="keyword"
            class="search-input"
            placeholder="搜索商品"
            confirm-type="search"
            @confirm="loadProducts"
          />
          <view class="search-btn" @tap="loadProducts">搜索</view>
        </view>
      </view>
    </view>

    <view class="content" :style="{ paddingTop: headerPad + 'px' }">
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
import { api } from '../../utils/request.js'

const statusBarHeight = ref(0)
const headerPad = ref(60)
const keyword = ref('')
const products = ref([])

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
    const res = await api.products({
      page: 1,
      page_size: 20,
      keyword: keyword.value || undefined,
    })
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
  loadProducts()
})

onShow(loadProducts)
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
.search-input {
  flex: 1;
  font-size: 26rpx;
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
