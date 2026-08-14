<template>
  <view class="page">
    <view class="card">
      <text class="title">发表追评</text>
      <text class="sub">{{ productTitle }}</text>
      <text class="hint">追评不能修改评分，可补充使用体验和实拍图</text>

      <textarea
        v-model="content"
        class="textarea"
        maxlength="500"
        placeholder="补充使用感受，帮助其他买家"
      />
      <text class="count">{{ content.length }}/500</text>

      <view class="imgs">
        <view v-for="(img, i) in images" :key="img" class="img-wrap">
          <image class="img" :src="fileUrl(img)" mode="aspectFill" />
          <text class="img-del" @tap="removeImg(i)">×</text>
        </view>
        <view v-if="images.length < 6" class="add" @tap="pickImg">+</view>
      </view>

      <view class="btn" :class="{ disabled: saving }" @tap="submit">
        {{ saving ? '提交中...' : '发布追评' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api, fileUrl, getToken, uploadImage } from '../../utils/request.js'

const productId = ref(0)
const reviewId = ref(0)
const productTitle = ref('商品追评')
const content = ref('')
const images = ref([])
const saving = ref(false)

onLoad(async (q) => {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  productId.value = Number(q.id || q.product_id || 0)
  reviewId.value = Number(q.review_id || 0)
  if (!productId.value) return
  try {
    const p = await api.productDetail(productId.value)
    productTitle.value = p.data?.title || productTitle.value
    if (!reviewId.value) {
      const el = await api.reviewEligibility(productId.value)
      reviewId.value = el.data?.review_id || 0
      if (el.data?.appended) {
        uni.showToast({ title: '已经追评过了', icon: 'none' })
      }
    }
  } catch (e) {
    // handled
  }
})

function removeImg(i) {
  images.value.splice(i, 1)
}

function pickImg() {
  uni.chooseImage({
    count: 6 - images.value.length,
    sizeType: ['compressed'],
    success: async (res) => {
      const paths = res.tempFilePaths || []
      for (const p of paths) {
        try {
          const up = await uploadImage(p)
          if (up?.data?.url) images.value.push(up.data.url)
        } catch (e) {
          // handled
        }
      }
    },
  })
}

async function submit() {
  if (!content.value.trim() && !images.value.length) {
    uni.showToast({ title: '请填写文字或上传图片', icon: 'none' })
    return
  }
  if (!reviewId.value) {
    uni.showToast({ title: '未找到可追评的评价', icon: 'none' })
    return
  }
  if (saving.value) return
  saving.value = true
  try {
    await api.reviewAppend(productId.value, reviewId.value, {
      content: content.value.trim(),
      images: images.value,
    })
    uni.showToast({ title: '追评成功', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (e) {
    // handled
  } finally {
    saving.value = false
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
  color: #222;
  display: block;
}
.sub {
  display: block;
  margin-top: 8rpx;
  font-size: 26rpx;
  color: #666;
}
.hint {
  display: block;
  margin: 16rpx 0 24rpx;
  font-size: 22rpx;
  color: #999;
}
.textarea {
  width: 100%;
  min-height: 200rpx;
  background: #f7f7f7;
  border-radius: 12rpx;
  padding: 20rpx;
  font-size: 28rpx;
  box-sizing: border-box;
}
.count {
  display: block;
  text-align: right;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #bbb;
}
.imgs {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  margin-top: 24rpx;
}
.img-wrap {
  position: relative;
  width: 160rpx;
  height: 160rpx;
}
.img {
  width: 160rpx;
  height: 160rpx;
  border-radius: 12rpx;
  background: #eee;
}
.img-del {
  position: absolute;
  top: -8rpx;
  right: -8rpx;
  width: 36rpx;
  height: 36rpx;
  line-height: 32rpx;
  text-align: center;
  background: #333;
  color: #fff;
  border-radius: 50%;
  font-size: 28rpx;
}
.add {
  width: 160rpx;
  height: 160rpx;
  border-radius: 12rpx;
  background: #f7f7f7;
  color: #bbb;
  font-size: 64rpx;
  display: flex;
  align-items: center;
  justify-content: center;
}
.btn {
  margin-top: 40rpx;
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
