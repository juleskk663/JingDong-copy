<template>
  <view class="page">
    <view v-if="!items.length" class="empty">购物车空空如也</view>
    <view v-for="item in items" :key="item.id" class="card">
      <view class="img placeholder"></view>
      <view class="info">
        <text class="title">{{ item.title }}</text>
        <text class="price">¥{{ item.price }}</text>
        <view class="ops">
          <text class="qty-btn" @tap="changeQty(item, -1)">-</text>
          <text class="qty">{{ item.quantity }}</text>
          <text class="qty-btn" @tap="changeQty(item, 1)">+</text>
          <text class="del" @tap="remove(item)">删除</text>
        </view>
      </view>
    </view>
    <view class="footer" v-if="items.length">
      <text class="total">合计 ¥{{ total }}</text>
      <view class="btn" @tap="checkout">去结算</view>
    </view>
    <TabBar current="cart" />
  </view>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, getToken } from '../../utils/request.js'

const items = ref([])

const total = computed(() =>
  items.value
    .reduce((sum, i) => sum + Number(i.price) * Number(i.quantity), 0)
    .toFixed(2)
)

async function load() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  const res = await api.cartList()
  items.value = res.data || []
}

async function changeQty(item, delta) {
  const q = item.quantity + delta
  if (q < 1) return
  await api.cartUpdate(item.id, { quantity: q })
  item.quantity = q
}

async function remove(item) {
  await api.cartDelete(item.id)
  items.value = items.value.filter((x) => x.id !== item.id)
}

function checkout() {
  const ids = items.value.map((i) => i.id).join(',')
  uni.navigateTo({ url: `/pages/order/confirm?cart_ids=${ids}` })
}

onMounted(load)
onShow(load)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 16rpx;
  padding-bottom: 200rpx;
}
.card {
  display: flex;
  gap: 16rpx;
  background: #fff;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 16rpx;
}
.img {
  width: 140rpx;
  height: 140rpx;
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
}
.price {
  display: block;
  color: #e1251b;
  font-weight: 700;
  margin: 8rpx 0;
}
.ops {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.qty-btn {
  width: 48rpx;
  height: 48rpx;
  text-align: center;
  line-height: 48rpx;
  background: #f5f5f5;
  border-radius: 8rpx;
}
.del {
  margin-left: auto;
  color: #999;
  font-size: 24rpx;
}
.footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 110rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  padding: 16rpx 24rpx;
  border-top: 1rpx solid #eee;
}
.total {
  color: #e1251b;
  font-size: 32rpx;
  font-weight: 700;
}
.btn {
  background: #e1251b;
  color: #fff;
  padding: 16rpx 40rpx;
  border-radius: 32rpx;
}
.empty {
  text-align: center;
  color: #999;
  padding: 120rpx 0;
}
</style>
