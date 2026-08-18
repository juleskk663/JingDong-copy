<template>
  <view class="page">
    <view class="layout">
      <scroll-view class="left" scroll-y>
        <view
          v-for="c in categories"
          :key="c.id"
          class="cat"
          :class="{ active: activeId === c.id }"
          @tap="selectCat(c.id)"
        >{{ c.name }}</view>
      </scroll-view>
      <scroll-view class="right" scroll-y>
        <view
          v-for="p in products"
          :key="p.id"
          class="item"
          @tap="goDetail(p.id)"
        >
          <image
            v-if="p.cover_url"
            class="img"
            :src="fileUrl(p.cover_url)"
            mode="aspectFill"
            lazy-load
          />
          <view v-else class="img placeholder"></view>
          <view class="info">
            <text class="title">{{ p.title }}</text>
            <text class="price">¥{{ p.price }}</text>
          </view>
        </view>
        <view v-if="!products.length" class="empty">暂无商品</view>
      </scroll-view>
    </view>
    <TabBar current="category" />
  </view>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, fileUrl } from '../../utils/request.js'

const categories = ref([])
const products = ref([])
const activeId = ref(null)
const pendingCatId = ref(null)

function applyJump() {
  const id = pendingCatId.value
  if (!id || !categories.value.length) return
  const exists = categories.value.some((c) => c.id === id)
  pendingCatId.value = null
  if (!exists) return
  activeId.value = id
  loadProducts()
}

async function loadCats() {
  const res = await api.categories()
  categories.value = res.data || []
  if (pendingCatId.value) {
    applyJump()
    return
  }
  if (categories.value.length) {
    activeId.value = categories.value[0].id
    await loadProducts()
  }
}

async function loadProducts() {
  const res = await api.products({
    category_id: activeId.value,
    page: 1,
    page_size: 50,
  })
  products.value = res.data?.items || []
}

function selectCat(id) {
  activeId.value = id
  loadProducts()
}

function goDetail(id) {
  uni.navigateTo({ url: `/pages/product/detail?id=${id}` })
}

// 首页金刚区入口：自定义 TabBar 用 reLaunch，用 storage 传递目标分类
onShow(() => {
  const jump = Number(uni.getStorageSync('jump_cat_id') || 0)
  if (jump) {
    uni.removeStorageSync('jump_cat_id')
    pendingCatId.value = jump
    applyJump()
  }
})

onMounted(loadCats)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 120rpx;
}
.layout {
  display: flex;
  height: calc(100vh - 120rpx);
}
.left {
  width: 180rpx;
  background: #f8f8f8;
  height: 100%;
}
.cat {
  padding: 28rpx 16rpx;
  font-size: 26rpx;
  color: #666;
  text-align: center;
}
.cat.active {
  background: #fff;
  color: #e1251b;
  font-weight: 600;
}
.right {
  flex: 1;
  height: 100%;
  background: #fff;
  padding: 16rpx;
}
.item {
  display: flex;
  gap: 16rpx;
  padding: 16rpx 0;
  border-bottom: 1rpx solid #f0f0f0;
}
.img {
  width: 120rpx;
  height: 120rpx;
  border-radius: 8rpx;
}
.placeholder {
  background: #ececec;
}
.info {
  flex: 1;
}
.title {
  font-size: 26rpx;
  color: #333;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.price {
  display: block;
  margin-top: 12rpx;
  color: #e1251b;
  font-weight: 700;
}
.empty {
  text-align: center;
  color: #999;
  padding: 80rpx 0;
}
</style>
