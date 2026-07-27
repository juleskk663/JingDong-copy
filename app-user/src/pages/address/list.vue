<template>
  <view class="page">
    <view v-if="!list.length && !loading" class="empty">
      <text class="empty-title">还没有收货地址</text>
      <text class="empty-sub">预先添加，下单时一键选用</text>
      <view class="empty-btn" @tap="goAdd">+ 新增地址</view>
    </view>

    <view v-for="item in list" :key="item.id" class="card">
      <view class="top" @tap="goEdit(item.id)">
        <view class="name-row">
          <text class="name">{{ item.receiver_name }}</text>
          <text class="phone">{{ item.phone }}</text>
          <text v-if="item.tag" class="tag">{{ item.tag }}</text>
          <text v-if="item.is_default" class="tag default">默认</text>
        </view>
        <text class="addr">{{ item.region }}{{ item.detail }}</text>
      </view>
      <view class="ops">
        <view class="op" @tap="setDefault(item)">
          <view class="radio" :class="{ on: item.is_default }" />
          <text>{{ item.is_default ? '默认地址' : '设为默认' }}</text>
        </view>
        <view class="op-right">
          <text class="link" @tap="goEdit(item.id)">编辑</text>
          <text class="link danger" @tap="remove(item)">删除</text>
        </view>
      </view>
    </view>

    <view class="footer">
      <view class="btn" @tap="goAdd">新增收货地址</view>
    </view>
  </view>
</template>

<script setup>
import { ref } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken } from '../../utils/request.js'

const list = ref([])
const loading = ref(false)

async function refresh() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  loading.value = true
  try {
    const res = await api.addressList()
    list.value = res.data || []
  } catch (e) {
    list.value = []
  } finally {
    loading.value = false
  }
}

function goAdd() {
  uni.navigateTo({ url: '/pages/address/edit' })
}

function goEdit(id) {
  uni.navigateTo({ url: `/pages/address/edit?id=${id}` })
}

async function setDefault(item) {
  if (item.is_default) return
  try {
    await api.addressUpdate(item.id, {
      receiver_name: item.receiver_name,
      phone: item.phone,
      region: item.region,
      detail: item.detail,
      tag: item.tag,
      is_default: true,
    })
    uni.showToast({ title: '已设为默认', icon: 'none' })
    refresh()
  } catch (e) {
    // handled
  }
}

function remove(item) {
  uni.showModal({
    title: '删除地址',
    content: '确定删除该收货地址吗？',
    success: async (res) => {
      if (!res.confirm) return
      try {
        await api.addressDelete(item.id)
        uni.showToast({ title: '已删除', icon: 'none' })
        refresh()
      } catch (e) {
        // handled
      }
    },
  })
}

onShow(refresh)
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding: 24rpx;
  padding-bottom: 160rpx;
  box-sizing: border-box;
}
.empty {
  background: #fff;
  border-radius: 20rpx;
  padding: 80rpx 40rpx;
  text-align: center;
}
.empty-title {
  display: block;
  font-size: 32rpx;
  font-weight: 600;
  color: #333;
}
.empty-sub {
  display: block;
  margin-top: 12rpx;
  font-size: 24rpx;
  color: #999;
}
.empty-btn {
  display: inline-block;
  margin-top: 36rpx;
  border: 1rpx solid #ddd;
  border-radius: 32rpx;
  padding: 14rpx 36rpx;
  font-size: 26rpx;
  color: #333;
}
.card {
  background: #fff;
  border-radius: 20rpx;
  padding: 28rpx;
  margin-bottom: 20rpx;
}
.name-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 12rpx;
}
.name {
  font-size: 30rpx;
  font-weight: 600;
  color: #222;
}
.phone {
  font-size: 28rpx;
  color: #666;
}
.tag {
  font-size: 20rpx;
  color: #666;
  border: 1rpx solid #ddd;
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
}
.tag.default {
  color: #e1251b;
  border-color: #e1251b;
  background: #fff5f4;
}
.addr {
  display: block;
  margin-top: 14rpx;
  font-size: 26rpx;
  color: #666;
  line-height: 1.5;
}
.ops {
  margin-top: 24rpx;
  padding-top: 20rpx;
  border-top: 1rpx solid #f0f0f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.op {
  display: flex;
  align-items: center;
  gap: 10rpx;
  font-size: 24rpx;
  color: #666;
}
.radio {
  width: 32rpx;
  height: 32rpx;
  border-radius: 50%;
  border: 2rpx solid #ccc;
  box-sizing: border-box;
}
.radio.on {
  border-color: #e1251b;
  background: radial-gradient(circle, #e1251b 45%, #fff 50%);
}
.op-right {
  display: flex;
  gap: 28rpx;
}
.link {
  font-size: 26rpx;
  color: #666;
}
.link.danger {
  color: #e1251b;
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
</style>
