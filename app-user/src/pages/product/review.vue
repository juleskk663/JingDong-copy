<template>
  <view class="page">
    <view class="card">
      <text class="title">评价商品</text>
      <text class="sub">{{ productTitle }}</text>

      <text class="label">综合评价</text>
      <view class="level-row">
        <view
          v-for="l in levels"
          :key="l.value"
          class="level"
          :class="{ active: form.level === l.value }"
          @tap="form.level = l.value"
        >{{ l.label }}</view>
      </view>

      <view v-for="s in scoreFields" :key="s.key" class="score-row">
        <text class="score-label">{{ s.label }}</text>
        <view class="stars">
          <text
            v-for="n in 10"
            :key="n"
            class="star"
            :class="{ on: form[s.key] >= n }"
            @tap="form[s.key] = n"
          >★</text>
        </view>
        <text class="score-val">{{ form[s.key] }}</text>
      </view>

      <text class="label">评价内容</text>
      <textarea
        v-model="form.content"
        class="textarea"
        maxlength="500"
        placeholder="说说你的使用体验吧"
      />

      <view class="anon-row" @tap="form.is_anonymous = !form.is_anonymous">
        <view class="checkbox" :class="{ checked: form.is_anonymous }">
          <text v-if="form.is_anonymous" class="check">✓</text>
        </view>
        <view class="anon-text">
          <text class="anon-title">匿名评价</text>
          <text class="anon-sub">勾选后不展示头像与昵称</text>
        </view>
      </view>

      <view class="btn" :class="{ disabled: loading }" @tap="submit">
        {{ loading ? '提交中...' : '提交评价' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const levels = [
  { value: 'good', label: '好评' },
  { value: 'mid', label: '中评' },
  { value: 'bad', label: '差评' },
]
const scoreFields = [
  { key: 'score_overall', label: '整体' },
  { key: 'score_logistics', label: '物流' },
  { key: 'score_aftersale', label: '售后' },
  { key: 'score_consult', label: '咨询' },
]

const productId = ref(0)
const productTitle = ref('')
const loading = ref(false)
const form = reactive({
  level: 'good',
  content: '',
  score_overall: 10,
  score_logistics: 10,
  score_aftersale: 10,
  score_consult: 10,
  is_anonymous: false,
})

onLoad(async (q) => {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  productId.value = Number(q.id)
  try {
    const res = await api.productDetail(productId.value)
    productTitle.value = res.data.title
  } catch (e) {
    // handled
  }
})

async function submit() {
  if (loading.value) return
  loading.value = true
  try {
    await api.createReview(productId.value, { ...form })
    uni.showToast({ title: '评价成功', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (e) {
    // handled
  } finally {
    loading.value = false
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
  border-radius: 16rpx;
  padding: 32rpx;
}
.title {
  font-size: 34rpx;
  font-weight: 700;
  display: block;
}
.sub {
  display: block;
  margin-top: 8rpx;
  margin-bottom: 28rpx;
  color: #999;
  font-size: 24rpx;
}
.label {
  display: block;
  font-size: 26rpx;
  color: #666;
  margin: 20rpx 0 12rpx;
}
.level-row {
  display: flex;
  gap: 16rpx;
}
.level {
  flex: 1;
  text-align: center;
  height: 68rpx;
  line-height: 68rpx;
  border-radius: 12rpx;
  background: #f7f7f7;
  border: 1rpx solid #e8e8e8;
  font-size: 28rpx;
  color: #666;
}
.level.active {
  color: #e1251b;
  border-color: #e1251b;
  background: #fff5f4;
  font-weight: 600;
}
.score-row {
  display: flex;
  align-items: center;
  padding: 12rpx 0;
}
.score-label {
  width: 72rpx;
  font-size: 26rpx;
  color: #666;
  flex-shrink: 0;
}
.stars {
  flex: 1;
  display: flex;
  flex-wrap: wrap;
}
.star {
  font-size: 28rpx;
  color: #ddd;
  margin-right: 2rpx;
}
.star.on {
  color: #e1251b;
}
.score-val {
  width: 48rpx;
  text-align: right;
  color: #e1251b;
  font-size: 26rpx;
  font-weight: 600;
}
.textarea {
  width: 100%;
  min-height: 160rpx;
  background: #f7f7f7;
  border-radius: 12rpx;
  padding: 20rpx;
  font-size: 28rpx;
  box-sizing: border-box;
}
.anon-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
  margin-top: 28rpx;
}
.checkbox {
  width: 36rpx;
  height: 36rpx;
  border: 2rpx solid #ccc;
  border-radius: 6rpx;
  display: flex;
  align-items: center;
  justify-content: center;
  box-sizing: border-box;
  flex-shrink: 0;
}
.checkbox.checked {
  background: #e1251b;
  border-color: #e1251b;
}
.check {
  color: #fff;
  font-size: 22rpx;
  line-height: 1;
}
.anon-text {
  flex: 1;
}
.anon-title {
  display: block;
  font-size: 28rpx;
  color: #333;
}
.anon-sub {
  display: block;
  margin-top: 4rpx;
  font-size: 22rpx;
  color: #999;
}
.btn {
  margin-top: 32rpx;
  background: #e1251b;
  color: #fff;
  text-align: center;
  height: 88rpx;
  line-height: 88rpx;
  border-radius: 44rpx;
  font-size: 30rpx;
  font-weight: 600;
}
.btn.disabled {
  opacity: 0.6;
}
</style>
