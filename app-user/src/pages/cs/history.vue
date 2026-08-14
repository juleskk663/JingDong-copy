<template>
  <view class="page">
    <view v-if="!list.length && !loading" class="empty">暂无已结束的聊天记录</view>
    <view
      v-for="item in list"
      :key="item.id"
      class="card"
      @tap="open(item.id)"
    >
      <view class="top">
        <text class="title">官方客服</text>
        <text class="tag">已结束</text>
      </view>
      <text class="preview">{{ item.last_preview || '暂无消息' }}</text>
      <text class="time">{{ item.last_message_at || item.created_at }}</text>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const list = ref([])
const loading = ref(false)

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  loading.value = true
  try {
    const res = await api.csSessions({ page: 1, page_size: 50, status: 'closed' })
    list.value = (res.data?.items || []).filter((s) => s.status === 'closed')
  } catch (e) {
    list.value = []
  } finally {
    loading.value = false
  }
}

function open(id) {
  uni.navigateTo({ url: `/pages/cs/chat?id=${id}&history=1` })
}

onShow(load)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
  box-sizing: border-box;
}
.empty {
  text-align: center;
  color: #999;
  padding: 80rpx 0;
  font-size: 26rpx;
}
.card {
  background: #fff;
  border-radius: 16rpx;
  padding: 28rpx;
  margin-bottom: 16rpx;
}
.top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.title {
  font-size: 30rpx;
  font-weight: 600;
  color: #222;
}
.tag {
  font-size: 22rpx;
  color: #999;
  background: #f5f5f5;
  border-radius: 8rpx;
  padding: 4rpx 12rpx;
}
.preview {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  color: #666;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.time {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
  color: #bbb;
}
</style>
