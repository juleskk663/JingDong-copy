<template>
  <view class="page">
    <view class="header">
      <view class="nav">
        <view class="back" @tap="goBack">‹</view>
        <view class="search-bar">
          <input
            v-model="keyword"
            class="search-input"
            :placeholder="searchType === 'merchant' ? '搜索店铺' : '搜索商品'"
            confirm-type="search"
            focus
            placeholder-class="ph"
            @confirm="doSearch"
          />
        </view>
        <view class="search-btn" @tap="doSearch">搜索</view>
      </view>
      <view class="type-tabs">
        <view
          class="type-tab"
          :class="{ active: searchType === 'product' }"
          @tap="searchType = 'product'"
        >商品</view>
        <view
          class="type-tab"
          :class="{ active: searchType === 'merchant' }"
          @tap="searchType = 'merchant'"
        >店铺</view>
      </view>
    </view>

    <view class="section">
      <view class="section-head">
        <text class="section-title">搜索历史</text>
        <text v-if="history.length" class="clear" @tap="clearHistory">清除</text>
      </view>
      <view v-if="history.length" class="chips">
        <view
          v-for="h in history"
          :key="h"
          class="chip"
          @tap="doSearch(h)"
        >{{ h }}</view>
      </view>
      <text v-else class="empty-hint">暂无搜索记录</text>
    </view>

    <view class="section">
      <view class="section-head">
        <text class="section-title">搜索推荐</text>
      </view>
      <view class="suggest-grid">
        <view
          v-for="s in suggests"
          :key="s"
          class="suggest"
          @tap="doSearch(s)"
        >{{ s }}</view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'
import { getSearchHistory, addSearchHistory, clearSearchHistory } from '../../utils/search.js'

const keyword = ref('')
const searchType = ref('product')
const history = ref([])
const suggests = ref([])

const FALLBACK = ['蛋白粉', 'iPhone', '空气炸锅', '戴森', '小米手环', '坚果', '跑鞋', '零食']

function goBack() {
  safeBack()
}

function loadHistory() {
  history.value = getSearchHistory()
}

async function loadSuggests() {
  try {
    const res = await api.products({ page: 1, page_size: 8, sort: 'sold' })
    const titles = (res.data?.items || [])
      .map((p) => (p.title || '').split(/\s+/)[0])
      .filter(Boolean)
    suggests.value = [...new Set(titles)].slice(0, 8)
    if (!suggests.value.length) suggests.value = FALLBACK
  } catch (e) {
    suggests.value = FALLBACK
  }
}

function doSearch(text) {
  const k = String(typeof text === 'string' ? text : keyword.value).trim()
  if (!k) {
    uni.showToast({ title: '请输入搜索内容', icon: 'none' })
    return
  }
  keyword.value = k
  addSearchHistory(k)
  loadHistory()
  uni.navigateTo({
    url: `/pages/search/result?keyword=${encodeURIComponent(k)}&type=${searchType.value}`,
  })
}

function clearHistory() {
  uni.showModal({
    title: '清除搜索历史',
    content: '确定清空全部搜索记录吗？',
    success: (res) => {
      if (!res.confirm) return
      history.value = clearSearchHistory()
    },
  })
}

onShow(() => {
  loadHistory()
  if (!suggests.value.length) loadSuggests()
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #fff;
}
.header {
  position: sticky;
  top: 0;
  z-index: 10;
  background: #fff;
  padding-top: env(safe-area-inset-top);
  border-bottom: 1rpx solid #f0f0f0;
}
.nav {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 12rpx 20rpx 8rpx;
}
.type-tabs {
  display: flex;
  gap: 16rpx;
  padding: 0 20rpx 16rpx;
}
.type-tab {
  height: 52rpx;
  line-height: 52rpx;
  padding: 0 24rpx;
  border-radius: 26rpx;
  background: #f5f5f5;
  color: #666;
  font-size: 24rpx;
}
.type-tab.active {
  background: #fff5f4;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
.back {
  width: 48rpx;
  height: 56rpx;
  line-height: 52rpx;
  text-align: center;
  font-size: 44rpx;
  color: #333;
  flex-shrink: 0;
}
.search-bar {
  flex: 1;
  height: 64rpx;
  background: #f5f5f5;
  border-radius: 32rpx;
  padding: 0 24rpx;
  display: flex;
  align-items: center;
}
.search-input {
  flex: 1;
  font-size: 26rpx;
  color: #222;
}
.ph {
  color: #bbb;
}
.search-btn {
  flex-shrink: 0;
  background: #e1251b;
  color: #fff;
  font-size: 26rpx;
  height: 64rpx;
  line-height: 64rpx;
  padding: 0 24rpx;
  border-radius: 8rpx;
  font-weight: 600;
}
.section {
  padding: 28rpx 24rpx 8rpx;
}
.section-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20rpx;
}
.section-title {
  font-size: 30rpx;
  font-weight: 700;
  color: #222;
}
.clear {
  font-size: 24rpx;
  color: #999;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
}
.chip {
  background: #f5f5f5;
  color: #333;
  font-size: 24rpx;
  padding: 12rpx 24rpx;
  border-radius: 28rpx;
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.empty-hint {
  font-size: 24rpx;
  color: #bbb;
}
.suggest-grid {
  display: flex;
  flex-wrap: wrap;
}
.suggest {
  width: 50%;
  box-sizing: border-box;
  padding: 18rpx 12rpx 18rpx 0;
  font-size: 26rpx;
  color: #333;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
</style>
