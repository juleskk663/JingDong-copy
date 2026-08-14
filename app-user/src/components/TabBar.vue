<template>
  <view class="tab-bar">
    <view
      v-for="tab in tabs"
      :key="tab.path"
      class="tab-item"
      :class="{ active: current === tab.key }"
      @tap="go(tab)"
    >
      <view class="icon-wrap">
        <text class="tab-name">{{ tab.name }}</text>
        <view v-if="tab.key === 'msg' && unread > 0" class="badge">
          {{ unread > 99 ? '99+' : unread }}
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api, getToken } from '../utils/request.js'

const props = defineProps({
  current: { type: String, default: 'home' },
})

const unread = ref(0)

const tabs = [
  { key: 'home', name: '首页', path: '/pages/index/index' },
  { key: 'category', name: '分类', path: '/pages/category/index' },
  { key: 'msg', name: '消息', path: '/pages/msg/index' },
  { key: 'cart', name: '购物车', path: '/pages/cart/index' },
  { key: 'user', name: '我的', path: '/pages/user/index' },
]

async function loadUnread() {
  if (!getToken()) {
    unread.value = 0
    return
  }
  try {
    const res = await api.inboxUnread()
    unread.value = res.data?.total || 0
  } catch (e) {
    unread.value = 0
  }
}

function go(tab) {
  if (tab.key === props.current) return
  uni.reLaunch({ url: tab.path })
}

onMounted(loadUnread)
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
.icon-wrap {
  position: relative;
  display: inline-block;
}
.tab-name {
  font-size: 24rpx;
  color: #666;
}
.tab-item.active .tab-name {
  color: #e1251b;
  font-weight: 600;
}
.badge {
  position: absolute;
  top: -10rpx;
  right: -28rpx;
  min-width: 28rpx;
  height: 28rpx;
  line-height: 28rpx;
  padding: 0 8rpx;
  border-radius: 14rpx;
  background: #e1251b;
  color: #fff;
  font-size: 18rpx;
  text-align: center;
}
</style>
