<template>
  <view class="page">
    <view class="card">
      <view class="row">
        <text class="label">收货人</text>
        <input
          v-model="form.receiver_name"
          class="input"
          maxlength="50"
          placeholder="请填写收货人姓名"
          placeholder-class="ph"
        />
      </view>
      <view class="row">
        <text class="label">手机号</text>
        <input
          v-model="form.phone"
          class="input"
          type="number"
          maxlength="20"
          placeholder="请填写收货人手机号"
          placeholder-class="ph"
        />
      </view>
    </view>

    <view class="card">
      <view class="row">
        <text class="label">所在地区</text>
        <input
          v-model="form.region"
          class="input"
          maxlength="120"
          placeholder="如：浙江省宁波市江北区"
          placeholder-class="ph"
        />
      </view>
      <view class="row col">
        <text class="label">详细地址</text>
        <textarea
          v-model="form.detail"
          class="textarea"
          maxlength="200"
          placeholder="为配送顺利，请确认门牌号准确"
          placeholder-class="ph"
        />
      </view>
    </view>

    <view class="card">
      <view class="row between" @tap="form.is_default = !form.is_default">
        <view>
          <text class="label block">设为购物默认地址</text>
          <text class="hint">下单时优先使用该地址</text>
        </view>
        <view class="radio" :class="{ on: form.is_default }" />
      </view>
      <view class="tags-block">
        <text class="label block">地址标签</text>
        <view class="tags">
          <view
            v-for="t in tags"
            :key="t"
            class="chip"
            :class="{ active: form.tag === t }"
            @tap="form.tag = form.tag === t ? '' : t"
          >
            {{ t }}
          </view>
        </view>
      </view>
    </view>

    <view class="footer">
      <view class="btn" :class="{ disabled: saving }" @tap="save">
        {{ saving ? '保存中...' : '确认' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const tags = ['家', '公司', '学校']
const addressId = ref(null)
const saving = ref(false)
const form = ref({
  receiver_name: '',
  phone: '',
  region: '',
  detail: '',
  tag: '',
  is_default: true,
})

onLoad(async (query) => {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  if (query.id) {
    addressId.value = Number(query.id)
    uni.setNavigationBarTitle({ title: '编辑收货地址' })
    try {
      const res = await api.addressList()
      const found = (res.data || []).find((a) => a.id === addressId.value)
      if (found) {
        form.value = {
          receiver_name: found.receiver_name,
          phone: found.phone,
          region: found.region,
          detail: found.detail,
          tag: found.tag || '',
          is_default: !!found.is_default,
        }
      }
    } catch (e) {
      // handled
    }
  } else {
    uni.setNavigationBarTitle({ title: '新增收货地址' })
  }
})

async function save() {
  const f = form.value
  if (!f.receiver_name.trim()) {
    uni.showToast({ title: '请填写收货人', icon: 'none' })
    return
  }
  if (!f.phone.trim() || f.phone.trim().length < 6) {
    uni.showToast({ title: '请填写正确手机号', icon: 'none' })
    return
  }
  if (!f.region.trim() && !f.detail.trim()) {
    uni.showToast({ title: '请填写地址', icon: 'none' })
    return
  }
  if (saving.value) return
  saving.value = true
  const payload = {
    receiver_name: f.receiver_name.trim(),
    phone: f.phone.trim(),
    region: f.region.trim(),
    detail: f.detail.trim(),
    tag: f.tag,
    is_default: !!f.is_default,
  }
  try {
    if (addressId.value) {
      await api.addressUpdate(addressId.value, payload)
    } else {
      await api.addressCreate(payload)
    }
    uni.showToast({ title: '已保存', icon: 'success' })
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
  padding-bottom: 160rpx;
  box-sizing: border-box;
}
.card {
  background: #fff;
  border-radius: 20rpx;
  padding: 8rpx 28rpx;
  margin-bottom: 20rpx;
}
.row {
  display: flex;
  align-items: center;
  padding: 28rpx 0;
  border-bottom: 1rpx solid #f0f0f0;
}
.row:last-child {
  border-bottom: none;
}
.row.col {
  flex-direction: column;
  align-items: stretch;
}
.row.between {
  justify-content: space-between;
}
.label {
  width: 140rpx;
  flex-shrink: 0;
  font-size: 28rpx;
  color: #333;
}
.label.block {
  width: auto;
  display: block;
}
.input {
  flex: 1;
  font-size: 28rpx;
  color: #222;
}
.textarea {
  margin-top: 16rpx;
  width: 100%;
  min-height: 140rpx;
  font-size: 28rpx;
  color: #222;
  line-height: 1.5;
}
.ph {
  color: #bbb;
}
.hint {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #999;
}
.radio {
  width: 40rpx;
  height: 40rpx;
  border-radius: 50%;
  border: 2rpx solid #ccc;
  box-sizing: border-box;
}
.radio.on {
  border-color: #e1251b;
  background: radial-gradient(circle, #e1251b 45%, #fff 50%);
}
.tags-block {
  padding: 8rpx 0 28rpx;
}
.tags {
  display: flex;
  flex-wrap: wrap;
  gap: 16rpx;
  margin-top: 20rpx;
}
.chip {
  border: 1rpx solid #e5e5e5;
  border-radius: 28rpx;
  padding: 12rpx 28rpx;
  font-size: 26rpx;
  color: #666;
  background: #f7f7f7;
}
.chip.active {
  color: #e1251b;
  border-color: #e1251b;
  background: #fff5f4;
}
.footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  padding: 20rpx 32rpx;
  padding-bottom: calc(20rpx + env(safe-area-inset-bottom));
  background: #fff;
}
.btn {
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
