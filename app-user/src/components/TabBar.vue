<template>
  <view class="tab-bar">
    <view
      v-for="tab in tabs"
      :key="tab.path"
      class="tab-item"
      :class="{ active: current === tab.key }"
      @tap="go(tab)"
    >
      <text class="tab-name">{{ tab.name }}</text>
    </view>
  </view>
</template>

<script setup>
const props = defineProps({
  current: { type: String, default: 'home' },
})

const tabs = [
  { key: 'home', name: '首页', path: '/pages/index/index' },
  { key: 'category', name: '分类', path: '/pages/category/index' },
  { key: 'cart', name: '购物车', path: '/pages/cart/index' },
  { key: 'user', name: '我的', path: '/pages/user/index' },
]

function go(tab) {
  if (tab.key === props.current) return
  uni.reLaunch({ url: tab.path })
}
</script>

<style scoped>
.tab-bar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  background: #fff;
  border-top: 1rpx solid #eee;
  padding: 12rpx 0;
  padding-bottom: calc(12rpx + env(safe-area-inset-bottom));
  z-index: 100;
}
.tab-item {
  flex: 1;
  text-align: center;
}
.tab-name {
  font-size: 24rpx;
  color: #666;
}
.tab-item.active .tab-name {
  color: #e1251b;
  font-weight: 600;
}
</style>
