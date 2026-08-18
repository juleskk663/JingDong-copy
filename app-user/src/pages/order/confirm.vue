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
      <text v-if="item.original_price" class="origin">原价 ¥{{ item.original_price }}</text>
    </view>

    <view v-if="!seckillActivityId" class="card coupon" @tap="pickCoupon">
      <view>
        <text class="coupon-label">优惠券</text>
        <text class="coupon-sub">{{ couponHint }}</text>
      </view>
      <text class="arrow">›</text>
    </view>

    <view class="footer">
      <view>
        <text v-if="officialOff > 0" class="off">官方折扣 -¥{{ officialOff.toFixed(2) }}</text>
        <text v-else-if="discount > 0" class="off">已减 ¥{{ discount.toFixed(2) }}</text>
        <text class="total">应付 ¥{{ payTotal }}</text>
      </view>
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
const seckillActivityId = ref(0)
const addresses = ref([])
const selected = ref(null)
const coupons = ref([])
const selectedCoupon = ref(null)

const addressText = computed(() => {
  if (!selected.value) return ''
  const a = selected.value
  return `${a.receiver_name} ${a.phone} ${a.region}${a.detail}`
})

const goodsTotal = computed(() =>
  preview.value.reduce((s, i) => s + Number(i.price) * Number(i.quantity), 0)
)
const categoryIds = computed(() => {
  const ids = preview.value.map((i) => Number(i.category_id)).filter(Boolean)
  return new Set(ids)
})

const usableCoupons = computed(() =>
  coupons.value.filter((c) => {
    if (c.status !== 'unused') return false
    if (typeof c.remaining_seconds === 'number' && c.remaining_seconds <= 0) return false
    if (typeof c.usable === 'boolean') return c.usable
    if (Number(c.min_amount) > goodsTotal.value) return false
    if (c.kind === 'hot' && c.category_id && !categoryIds.value.has(Number(c.category_id))) {
      return false
    }
    return true
  })
)

const officialOff = computed(() =>
  preview.value.reduce((s, i) => {
    const origin = Number(i.original_price || i.price) * Number(i.quantity)
    const sale = Number(i.price) * Number(i.quantity)
    return s + Math.max(0, origin - sale)
  }, 0)
)
const discount = computed(() => {
  if (seckillActivityId.value) return 0
  if (!selectedCoupon.value) return 0
  const d = Number(selectedCoupon.value.discount_amount) || 0
  const cap = selectedCoupon.value.eligible_amount
    ? Number(selectedCoupon.value.eligible_amount)
    : goodsTotal.value
  return Math.min(d, cap, goodsTotal.value)
})

const payTotal = computed(() => Math.max(0, goodsTotal.value - discount.value).toFixed(2))

const couponHint = computed(() => {
  if (selectedCoupon.value) {
    return `${selectedCoupon.value.name} -¥${discount.value.toFixed(2)}`
  }
  if (!usableCoupons.value.length) return '暂无可用'
  return `${usableCoupons.value.length} 张可用`
})

async function loadCoupons() {
  try {
    const pids = preview.value.map((i) => i.product_id).filter(Boolean)
    const params = { status: 'unused' }
    if (pids.length) {
      params.product_ids = pids.join(',')
      params.quantities = preview.value
        .filter((i) => i.product_id)
        .map((i) => i.quantity || 1)
        .join(',')
    }
    const res = await api.myCoupons(params)
    coupons.value = res.data || []
    if (
      selectedCoupon.value &&
      !usableCoupons.value.some((c) => c.id === selectedCoupon.value.id)
    ) {
      selectedCoupon.value = null
    }
  } catch (e) {
    coupons.value = []
  }
}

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
    }
  } else if (query.product_id) {
    const res = await api.productDetail(Number(query.product_id))
    buyNow.value = {
      product_id: res.data.id,
      quantity: Number(query.quantity || 1),
    }
    let price = res.data.price
    let original = res.data.original_price
    if (query.seckill && query.activity_id) {
      seckillActivityId.value = Number(query.activity_id)
      try {
        const ares = await api.activityProducts(seckillActivityId.value)
        const found = (ares.data?.items || []).find((p) => p.id === res.data.id)
        if (found) {
          price = found.seckill_price || found.price
          original = found.original_price || res.data.price
        }
      } catch (e) {
        // fallback regular
      }
    }
    preview.value = [
      {
        title: res.data.title,
        price,
        original_price: original,
        quantity: buyNow.value.quantity,
        category_id: res.data.category_id,
        product_id: res.data.id,
      },
    ]
  }
})

onShow(() => {
  loadAddresses()
  if (!seckillActivityId.value) loadCoupons()
})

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

function pickCoupon() {
  const usable = usableCoupons.value
  if (!usable.length) {
    uni.showToast({ title: '暂无可用优惠券', icon: 'none' })
    return
  }
  const items = usable.map(
    (c) => `${c.name} 满${Number(c.min_amount)}减${Number(c.discount_amount)}`
  )
  items.push('不使用优惠券')
  uni.showActionSheet({
    itemList: items,
    success: (res) => {
      if (res.tapIndex === items.length - 1) {
        selectedCoupon.value = null
        return
      }
      selectedCoupon.value = usable[res.tapIndex]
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
  if (selectedCoupon.value) payload.user_coupon_id = selectedCoupon.value.id
  if (seckillActivityId.value) payload.seckill_activity_id = seckillActivityId.value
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
.coupon {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.coupon-label {
  display: block;
  font-size: 28rpx;
  color: #333;
  font-weight: 600;
}
.coupon-sub {
  display: block;
  margin-top: 8rpx;
  font-size: 24rpx;
  color: #e1251b;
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
.origin {
  display: block;
  margin-top: 6rpx;
  font-size: 24rpx;
  color: #999;
  text-decoration: line-through;
}
.origin {
  display: block;
  margin-top: 6rpx;
  font-size: 24rpx;
  color: #999;
  text-decoration: line-through;
}
.origin {
  display: block;
  margin-top: 6rpx;
  font-size: 24rpx;
  color: #999;
  text-decoration: line-through;
}
.origin {
  display: block;
  margin-top: 6rpx;
  font-size: 24rpx;
  color: #999;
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
.off {
  display: block;
  font-size: 22rpx;
  color: #999;
  margin-bottom: 4rpx;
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
