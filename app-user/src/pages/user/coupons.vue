<template>
  <view class="page">
    <view class="tabs">
      <view
        class="tab"
        :class="{ on: tab === 'unused' }"
        @tap="tab = 'unused'"
      >
        未使用
      </view>
      <view class="tab" :class="{ on: tab === 'used' }" @tap="tab = 'used'">
        已使用
      </view>
      <view
        class="tab"
        :class="{ on: tab === 'expired' }"
        @tap="tab = 'expired'"
      >
        已过期
      </view>
    </view>

    <view v-if="!filtered.length && !loading" class="empty">
      {{ emptyText }}
    </view>

    <view
      v-for="c in filtered"
      :key="c.id"
      class="card"
      :class="{ used: c.status !== 'unused' }"
      @tap="goVenue(c)"
    >
      <view class="left">
        <text class="off">¥{{ Number(c.discount_amount).toFixed(0) }}</text>
        <text class="min">{{ minText(c) }}</text>
      </view>
      <view class="mid">
        <text class="name">{{ c.name }}</text>
        <text class="kind">{{ c.kind_label }} · 活动会场专用</text>
        <text class="hint">{{ remainText(c) }}</text>
      </view>
      <text class="arrow">›</text>
    </view>
  </view>
</template>

<script setup>
import { computed, onUnmounted, ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const tab = ref('unused')
const list = ref([])
const loading = ref(false)
const nowTick = ref(Date.now())
let timer = null

const filtered = computed(() =>
  list.value.filter((c) => {
    if (tab.value === 'used') return c.status === 'used'
    if (tab.value === 'expired') return c.status === 'expired'
    return c.status === 'unused'
  })
)

const emptyText = computed(() => {
  if (tab.value === 'used') return '暂无已使用的券'
  if (tab.value === 'expired') return '暂无过期优惠券'
  return '还没有可用优惠券'
})

function minText(c) {
  if (Number(c.min_amount) > 0) return `满${Number(c.min_amount)}元可用`
  return '无门槛'
}

function remainText(c) {
  if (c.status === 'used') return '已使用'
  if (c.status === 'expired') return '已过期'
  const end = c.expires_at ? new Date(c.expires_at).getTime() : 0
  if (!end) return '点击前往活动会场使用'
  const left = Math.max(0, end - nowTick.value)
  if (left <= 0) return '已过期'
  const h = Math.floor(left / 3600000)
  const m = Math.floor((left % 3600000) / 60000)
  if (h >= 24) {
    const d = Math.floor(h / 24)
    const rh = h % 24
    return `剩余 ${d}天${rh}小时`
  }
  if (h > 0) return `剩余 ${h}小时${m}分钟`
  const s = Math.floor((left % 60000) / 1000)
  return `剩余 ${m}分${s}秒`
}

async function refresh() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  loading.value = true
  try {
    const res = await api.myCoupons()
    list.value = res.data || []
  } catch (e) {
    list.value = []
  } finally {
    loading.value = false
  }
}

function goVenue(c) {
  if (!c.activity_id || c.status === 'expired') return
  uni.navigateTo({ url: `/pages/activity/detail?id=${c.activity_id}` })
}

onShow(() => {
  refresh()
  if (timer) clearInterval(timer)
  timer = setInterval(() => {
    nowTick.value = Date.now()
  }, 1000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
  box-sizing: border-box;
}
.tabs {
  display: flex;
  background: #fff;
  border-radius: 16rpx;
  margin-bottom: 20rpx;
  overflow: hidden;
}
.tab {
  flex: 1;
  text-align: center;
  padding: 24rpx 0;
  font-size: 28rpx;
  color: #666;
}
.tab.on {
  color: #e1251b;
  font-weight: 700;
  background: #fff5f4;
}
.empty {
  text-align: center;
  color: #999;
  padding: 80rpx 0;
}
.card {
  display: flex;
  align-items: center;
  background: #fff;
  border-radius: 16rpx;
  overflow: hidden;
  margin-bottom: 16rpx;
}
.card.used {
  opacity: 0.55;
}
.left {
  width: 180rpx;
  background: linear-gradient(180deg, #e1251b, #ff5a3d);
  color: #fff;
  text-align: center;
  padding: 28rpx 8rpx;
}
.off {
  display: block;
  font-size: 40rpx;
  font-weight: 800;
}
.min {
  display: block;
  margin-top: 6rpx;
  font-size: 20rpx;
}
.mid {
  flex: 1;
  padding: 20rpx 16rpx;
  min-width: 0;
}
.name {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #222;
}
.kind,
.hint {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: #888;
}
.arrow {
  color: #ccc;
  font-size: 40rpx;
  padding-right: 20rpx;
}
</style>
