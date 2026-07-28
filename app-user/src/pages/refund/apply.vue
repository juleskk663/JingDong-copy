<template>
  <view class="page">
    <view class="card">
      <text class="label">订单号 #{{ orderId }}</text>
      <text class="tip">提交后由商家审核；通过后需寄回商品，商家确认收货后完成退款。</text>
      <textarea
        v-model="reason"
        class="textarea"
        maxlength="200"
        placeholder="请填写退款原因"
        placeholder-class="ph"
      />
      <view class="btn" :class="{ disabled: submitting }" @tap="submit">
        {{ submitting ? '提交中...' : '提交申请' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api } from '../../utils/request.js'

const orderId = ref(0)
const reason = ref('')
const submitting = ref(false)

onLoad((q) => {
  orderId.value = Number(q.order_id)
})

async function submit() {
  if (!reason.value.trim()) {
    uni.showToast({ title: '请填写退款原因', icon: 'none' })
    return
  }
  if (submitting.value) return
  submitting.value = true
  try {
    await api.refundCreate({ order_id: orderId.value, reason: reason.value.trim() })
    uni.showToast({ title: '已提交，等待商家审核', icon: 'none' })
    setTimeout(() => uni.redirectTo({ url: '/pages/refund/list' }), 500)
  } catch (e) {
    // handled
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
}
.card {
  background: #fff;
  border-radius: 12rpx;
  padding: 24rpx;
}
.label {
  font-size: 28rpx;
  margin-bottom: 12rpx;
  display: block;
  color: #333;
  font-weight: 600;
}
.tip {
  display: block;
  font-size: 24rpx;
  color: #999;
  line-height: 1.5;
  margin-bottom: 20rpx;
}
.textarea {
  width: 100%;
  min-height: 200rpx;
  background: #f5f5f5;
  padding: 16rpx;
  border-radius: 8rpx;
  box-sizing: border-box;
  font-size: 28rpx;
  color: #222;
}
.ph {
  color: #bbb;
}
.btn {
  margin-top: 24rpx;
  background: #e1251b;
  color: #fff;
  text-align: center;
  padding: 20rpx;
  border-radius: 40rpx;
}
.btn.disabled {
  opacity: 0.6;
}
</style>
