<template>
  <view class="page">
    <view class="card addr" @tap="pickAddress">
      <view v-if="selected" class="addr-body">
        <view class="name-row">
          <text class="name">{{ selected.receiver_name }}</text>
          <text class="phone">{{ selected.phone }}</text>
          <text v-if="selected.is_default" class="tag">默认</text>
        </view>
        <text class="addr-text">{{ selected.region }}{{ selected.detail }}</text>
      </view>
      <view v-else class="addr-empty">
        <text class="empty-title">选择收货地址</text>
        <text class="empty-sub">点击添加或选用已有地址</text>
      </view>
      <text class="arrow">›</text>
    </view>

    <view class="card" v-for="(item, idx) in preview" :key="idx">
      <text class="title">{{ item.title }}</text>
      <text class="meta">x{{ item.quantity }} · ¥{{ item.price }}</text>
    </view>

    <view class="footer">
      <text class="total">应付 ¥{{ total }}</text>
      <view class="btn" @tap="submit">提交订单</view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const cartIds = ref([])
const buyNow = ref(null)
const preview = ref([])
const addresses = ref([])
const selected = ref(null)
const addressText = computed(() => {
  if (!selected.value) return ''
  const a = selected.value
  return `${a.receiver_name} ${a.phone} ${a.region}${a.detail}`
})

const total = computed(() =>
  preview.value
    .reduce((s, i) => s + Number(i.price) * Number(i.quantity), 0)
    .toFixed(2)
)

async function loadAddresses() {
  try {
    const res = await api.addressList()
    addresses.value = res.data || []
    if (!selected.value) {
      selected.value =
        addresses.value.find((a) => a.is_default) || addresses.value[0] || null
    } else {
      const latest = addresses.value.find((a) => a.id === selected.value.id)
      selected.value = latest || selected.value
    }
  } catch (e) {
    addresses.value = []
  }
}

onLoad(async (query) => {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  if (query.cart_ids) {
    cartIds.value = String(query.cart_ids)
      .split(',')
      .map((x) => Number(x))
      .filter(Boolean)
    const res = await api.cartList()
    preview.value = (res.data || []).filter(
      (i) => cartIds.value.includes(i.id) && i.available !== false && i.status !== 'off_sale'
    )
    if (!preview.value.length) {
      uni.showToast({ title: '所选商品已失效', icon: 'none' })
    }  } else if (query.product_id) {
    const res = await api.productDetail(Number(query.product_id))
    buyNow.value = {
      product_id: res.data.id,
      quantity: Number(query.quantity || 1),
    }
    preview.value = [
      {
        title: res.data.title,
        price: res.data.price,
        quantity: buyNow.value.quantity,
      },
    ]
  }
})

onShow(loadAddresses)

function pickAddress() {
  if (!addresses.value.length) {
    uni.navigateTo({ url: '/pages/address/edit' })
    return
  }
  const items = addresses.value.map(
    (a) => `${a.receiver_name} ${a.phone} ${a.region}${a.detail}`
  )
  items.push('+ 新增地址')
  uni.showActionSheet({
    itemList: items,
    success: (res) => {
      if (res.tapIndex === items.length - 1) {
        uni.navigateTo({ url: '/pages/address/edit' })
        return
      }
      selected.value = addresses.value[res.tapIndex]
    },
  })
}

async function submit() {
  if (!selected.value) {
    uni.showToast({ title: '请先添加收货地址', icon: 'none' })
    return
  }
  const payload = { address: addressText.value }
  if (cartIds.value.length) payload.cart_ids = cartIds.value
  else if (buyNow.value) payload.items = [buyNow.value]
  const res = await api.orderCreate(payload)
  uni.showToast({ title: '下单成功', icon: 'success' })
  setTimeout(() => {
    uni.redirectTo({ url: `/pages/order/detail?id=${res.data.id}` })
  }, 400)
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 16rpx;
  padding-bottom: 140rpx;
}
.card {
  background: #fff;
  border-radius: 12rpx;
  padding: 24rpx;
  margin-bottom: 16rpx;
}
.addr {
  display: flex;
  align-items: center;
}
.addr-body {
  flex: 1;
  min-width: 0;
}
.name-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
  flex-wrap: wrap;
}
.name {
  font-size: 30rpx;
  font-weight: 600;
  color: #222;
}
.phone {
  font-size: 26rpx;
  color: #666;
}
.tag {
  font-size: 20rpx;
  color: #e1251b;
  border: 1rpx solid #e1251b;
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
}
.addr-text {
  display: block;
  margin-top: 12rpx;
  font-size: 26rpx;
  color: #666;
  line-height: 1.5;
}
.addr-empty .empty-title {
  display: block;
  font-size: 28rpx;
  color: #333;
  font-weight: 600;
}
.addr-empty .empty-sub {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #999;
}
.arrow {
  color: #ccc;
  font-size: 36rpx;
  margin-left: 12rpx;
}
.title {
  font-size: 28rpx;
  color: #333;
}
.meta {
  display: block;
  margin-top: 8rpx;
  color: #e1251b;
}
.footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #fff;
  padding: 16rpx 24rpx;
  padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
}
.total {
  color: #e1251b;
  font-weight: 700;
  font-size: 32rpx;
}
.btn {
  background: #e1251b;
  color: #fff;
  padding: 16rpx 40rpx;
  border-radius: 32rpx;
}
</style>
