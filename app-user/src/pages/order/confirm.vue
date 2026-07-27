<template>
  <view class="page">
    <view class="card">
      <text class="label">收货地址</text>
      <input v-model="address" class="input" placeholder="请输入地址" />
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
import { onLoad } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const address = ref('默认地址')
const cartIds = ref([])
const buyNow = ref(null)
const preview = ref([])

const total = computed(() =>
  preview.value
    .reduce((s, i) => s + Number(i.price) * Number(i.quantity), 0)
    .toFixed(2)
)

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
    preview.value = (res.data || []).filter((i) => cartIds.value.includes(i.id))
  } else if (query.product_id) {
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

async function submit() {
  const payload = { address: address.value }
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
.label {
  font-size: 24rpx;
  color: #999;
}
.input {
  margin-top: 12rpx;
  background: #f5f5f5;
  padding: 16rpx;
  border-radius: 8rpx;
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
