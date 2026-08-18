<template>
  <view class="page">
    <view v-if="!loggedIn" class="guest">
      <text class="guest-title">登录后查看购物车</text>
      <text class="guest-sub">同步多端商品，下单更方便</text>
      <view class="guest-btn" @tap="goLogin">去登录</view>
    </view>

    <template v-else>
      <view v-if="!items.length" class="empty">购物车空空如也</view>
      <view
        v-for="item in items"
        :key="item.id"
        class="card"
        :class="{ invalid: !item.available }"
      >
        <view
          class="check"
          :class="{ on: item.checked, disabled: !item.available }"
          @tap="toggleItem(item)"
        />
        <view class="img" :class="{ placeholder: !item.cover_url }">
          <image
            v-if="item.cover_url"
            class="img-fill"
            :src="fileUrl(item.cover_url)"
            mode="aspectFill"
          />
          <view v-if="!item.available" class="invalid-mask">失效</view>
        </view>
        <view class="info">
          <view class="title-row">
            <text class="title">{{ item.title }}</text>
            <text v-if="!item.available" class="badge">已下架</text>
          </view>
          <text v-if="item.available" class="price">¥{{ item.price }}</text>
          <text v-else class="price muted">商品已失效，无法购买</text>
          <view class="ops">
            <template v-if="item.available">
              <text class="qty-btn" @tap="changeQty(item, -1)">-</text>
              <text class="qty">{{ item.quantity }}</text>
              <text class="qty-btn" @tap="changeQty(item, 1)">+</text>
            </template>
            <text v-else class="qty muted">x{{ item.quantity }}</text>
            <text class="del" @tap="remove(item)">删除</text>
          </view>
        </view>
      </view>
      <view class="footer" v-if="items.length">
        <view class="all" @tap="toggleAll">
          <view class="check" :class="{ on: allChecked, disabled: !validItems.length }" />
          <text class="all-text">全选</text>
        </view>
        <view class="total-wrap">
          <text class="total">合计 ¥{{ total }}</text>
          <text class="hint">已选 {{ selectedItems.length }} 件{{ invalidCount ? `，${invalidCount} 件失效未计入` : '' }}</text>
        </view>
        <view class="btn" :class="{ disabled: !selectedItems.length }" @tap="checkout">
          去结算{{ selectedItems.length ? `(${selectedItems.length})` : '' }}
        </view>
      </view>
    </template>
    <TabBar current="cart" />
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import TabBar from '../../components/TabBar.vue'
import { api, getToken, fileUrl } from '../../utils/request.js'

const items = ref([])
const loggedIn = ref(false)
const initialized = ref(false)

const validItems = computed(() => items.value.filter((i) => i.available !== false))
const invalidCount = computed(() => items.value.length - validItems.value.length)
const selectedItems = computed(() => validItems.value.filter((i) => i.checked))
const allChecked = computed(
  () => validItems.value.length > 0 && validItems.value.every((i) => i.checked)
)

const total = computed(() =>
  selectedItems.value
    .reduce((sum, i) => sum + Number(i.price) * Number(i.quantity), 0)
    .toFixed(2)
)

async function load() {
  loggedIn.value = !!getToken()
  if (!loggedIn.value) {
    items.value = []
    initialized.value = false
    return
  }
  const prevChecked = new Set(items.value.filter((i) => i.checked).map((i) => i.id))
  const keepPrev = initialized.value
  try {
    const res = await api.cartList()
    items.value = (res.data || []).map((i) => {
      const available = i.available !== false && i.status !== 'off_sale' && i.status !== 'deleted'
      return {
        ...i,
        available,
        checked: available && (keepPrev ? prevChecked.has(i.id) : true),
      }
    })
    initialized.value = true
  } catch (e) {
    items.value = []
  }
}

function toggleItem(item) {
  if (!item.available) {
    uni.showToast({ title: '失效商品不能结算', icon: 'none' })
    return
  }
  item.checked = !item.checked
}

function toggleAll() {
  if (!validItems.value.length) return
  const next = !allChecked.value
  items.value.forEach((i) => {
    if (i.available) i.checked = next
  })
}

function goLogin() {
  uni.navigateTo({ url: '/pages/auth/login' })
}

async function changeQty(item, delta) {
  if (!item.available) return
  const q = item.quantity + delta
  if (q < 1) return
  try {
    await api.cartUpdate(item.id, { quantity: q })
    item.quantity = q
  } catch (e) {
    load()
  }
}

async function remove(item) {
  await api.cartDelete(item.id)
  items.value = items.value.filter((x) => x.id !== item.id)
}

function checkout() {
  if (!selectedItems.value.length) {
    uni.showToast({ title: '请选择要结算的商品', icon: 'none' })
    return
  }
  const ids = selectedItems.value.map((i) => i.id).join(',')
  uni.navigateTo({ url: `/pages/order/confirm?cart_ids=${ids}` })
}

onShow(load)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 16rpx;
  padding-bottom: 200rpx;
}
.guest {
  background: #fff;
  border-radius: 16rpx;
  padding: 100rpx 40rpx;
  text-align: center;
  margin-top: 40rpx;
}
.guest-title {
  display: block;
  font-size: 32rpx;
  font-weight: 600;
  color: #333;
}
.guest-sub {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  color: #999;
}
.guest-btn {
  display: inline-block;
  margin-top: 36rpx;
  background: #e1251b;
  color: #fff;
  padding: 16rpx 56rpx;
  border-radius: 32rpx;
  font-size: 28rpx;
}
.card {
  display: flex;
  gap: 16rpx;
  background: #fff;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 16rpx;
  align-items: center;
}
.check {
  width: 36rpx;
  height: 36rpx;
  border-radius: 50%;
  border: 2rpx solid #ccc;
  box-sizing: border-box;
  flex-shrink: 0;
}
.check.on {
  border-color: #e1251b;
  background: radial-gradient(circle, #e1251b 45%, #fff 50%);
}
.check.disabled {
  border-color: #ddd;
  background: #f0f0f0;
}
.card.invalid {
  opacity: 0.72;
}
.img {
  position: relative;
  width: 140rpx;
  height: 140rpx;
  border-radius: 8rpx;
  overflow: hidden;
}
.img-fill {
  width: 100%;
  height: 100%;
  display: block;
}
.placeholder {
  background: #ececec;
}
.invalid-mask {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  color: #fff;
  font-size: 26rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.info {
  flex: 1;
  min-width: 0;
}
.title-row {
  display: flex;
  align-items: flex-start;
  gap: 12rpx;
}
.title {
  flex: 1;
  font-size: 26rpx;
  color: #333;
}
.badge {
  flex-shrink: 0;
  font-size: 20rpx;
  color: #999;
  border: 1rpx solid #ccc;
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
  line-height: 1.4;
}
.price {
  display: block;
  color: #e1251b;
  font-weight: 700;
  margin: 8rpx 0;
}
.price.muted {
  color: #999;
  font-weight: 400;
  font-size: 24rpx;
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
.qty.muted {
  color: #999;
  font-size: 24rpx;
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
  gap: 16rpx;
  background: #fff;
  padding: 16rpx 24rpx;
  border-top: 1rpx solid #eee;
}
.all {
  display: flex;
  align-items: center;
  gap: 10rpx;
  flex-shrink: 0;
}
.all-text {
  font-size: 24rpx;
  color: #666;
}
.total-wrap {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
}
.total {
  color: #e1251b;
  font-size: 32rpx;
  font-weight: 700;
}
.hint {
  font-size: 22rpx;
  color: #999;
  margin-top: 4rpx;
}
.btn {
  background: #e1251b;
  color: #fff;
  padding: 16rpx 40rpx;
  border-radius: 32rpx;
}
.btn.disabled {
  opacity: 0.45;
}
.empty {
  text-align: center;
  color: #999;
  padding: 120rpx 0;
}
</style>
