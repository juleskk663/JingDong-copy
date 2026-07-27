<template>
  <view class="page">
    <view class="card">
      <view class="cell" @tap="pickAvatar">
        <text class="label">头像</text>
        <view class="right">
          <view class="avatar" :style="avatarStyle(form.avatar)">
            <text class="avatar-letter">{{ letter }}</text>
          </view>
          <text class="arrow">›</text>
        </view>
      </view>

      <view class="cell">
        <text class="label">账号名</text>
        <text class="value readonly">{{ form.username }}</text>
      </view>

      <view class="cell">
        <text class="label">昵称</text>
        <input v-model="form.nickname" class="input" maxlength="50" placeholder="请输入昵称" />
      </view>

      <view class="cell" @tap="pickGender">
        <text class="label">性别</text>
        <view class="right">
          <text class="value">{{ genderLabel }}</text>
          <text class="arrow">›</text>
        </view>
      </view>

      <picker mode="date" :value="form.birthday || '2000-01-01'" @change="onBirthday">
        <view class="cell">
          <text class="label">出生日期</text>
          <view class="right">
            <text class="value" :class="{ placeholder: !form.birthday }">
              {{ form.birthday || '请填写您的生日' }}
            </text>
            <text class="arrow">›</text>
          </view>
        </view>
      </picker>

      <view class="cell last">
        <text class="label">注册日期</text>
        <text class="value readonly">{{ registerDate }}</text>
      </view>
    </view>

    <view v-if="showAvatarPicker" class="mask" @tap="showAvatarPicker = false">
      <view class="sheet" @tap.stop>
        <text class="sheet-title">选择头像颜色</text>
        <view class="presets">
          <view
            v-for="p in AVATAR_PRESETS"
            :key="p.id"
            class="preset"
            :class="{ active: form.avatar === p.id }"
            :style="{ background: p.bg }"
            @tap="chooseAvatar(p.id)"
          >
            <text class="avatar-letter">{{ letter }}</text>
          </view>
        </view>
        <view class="sheet-cancel" @tap="showAvatarPicker = false">取消</view>
      </view>
    </view>

    <view class="footer">
      <view class="btn" :class="{ disabled: saving }" @tap="save">
        {{ saving ? '保存中...' : '保存' }}
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onShow } from '@dcloudio/uni-app'
import { api, getToken, getUser, setAuth } from '../../utils/request.js'
import { AVATAR_PRESETS, avatarStyle, avatarLetter, GENDER_LABEL } from '../../utils/user.js'

const form = ref({
  username: '',
  nickname: '',
  avatar: '',
  gender: 'secret',
  birthday: '',
  created_at: '',
})
const saving = ref(false)
const showAvatarPicker = ref(false)

const letter = computed(() => avatarLetter(form.value))
const genderLabel = computed(() => GENDER_LABEL[form.value.gender] || '保密')
const registerDate = computed(() => {
  if (!form.value.created_at) return '-'
  const d = new Date(form.value.created_at)
  if (Number.isNaN(d.getTime())) return String(form.value.created_at).slice(0, 10)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
})

async function refresh() {
  if (!getToken()) {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  const cached = getUser() || {}
  form.value = {
    username: cached.username || '',
    nickname: cached.nickname || '',
    avatar: cached.avatar || 'preset:0',
    gender: cached.gender || 'secret',
    birthday: cached.birthday || '',
    created_at: cached.created_at || '',
  }
  try {
    const res = await api.me()
    form.value = {
      username: res.data.username,
      nickname: res.data.nickname || '',
      avatar: res.data.avatar || 'preset:0',
      gender: res.data.gender || 'secret',
      birthday: res.data.birthday || '',
      created_at: res.data.created_at || '',
    }
    setAuth(getToken(), res.data)
  } catch (e) {
    // handled
  }
}

function pickAvatar() {
  showAvatarPicker.value = true
}

function chooseAvatar(id) {
  form.value.avatar = id
  showAvatarPicker.value = false
}

function pickGender() {
  uni.showActionSheet({
    itemList: ['男', '女', '保密'],
    success: (res) => {
      form.value.gender = ['male', 'female', 'secret'][res.tapIndex]
    },
  })
}

function onBirthday(e) {
  form.value.birthday = e.detail.value
}

async function save() {
  if (saving.value) return
  saving.value = true
  try {
    const res = await api.updateMe({
      nickname: form.value.nickname.trim(),
      avatar: form.value.avatar,
      gender: form.value.gender,
      birthday: form.value.birthday,
    })
    setAuth(getToken(), res.data)
    uni.showToast({ title: '已保存', icon: 'success' })
    setTimeout(() => uni.navigateBack(), 400)
  } catch (e) {
    // handled
  } finally {
    saving.value = false
  }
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
.card {
  background: #fff;
  border-radius: 20rpx;
  overflow: hidden;
}
.cell {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 32rpx 28rpx;
  border-bottom: 1rpx solid #f0f0f0;
  min-height: 96rpx;
  box-sizing: border-box;
}
.cell.last {
  border-bottom: none;
}
.label {
  font-size: 28rpx;
  color: #333;
  flex-shrink: 0;
  width: 160rpx;
}
.right {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.value {
  font-size: 28rpx;
  color: #666;
  text-align: right;
}
.value.readonly {
  color: #999;
}
.value.placeholder {
  color: #bbb;
}
.input {
  flex: 1;
  text-align: right;
  font-size: 28rpx;
  color: #333;
}
.arrow {
  color: #ccc;
  font-size: 32rpx;
}
.avatar {
  width: 72rpx;
  height: 72rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.avatar-letter {
  color: #fff;
  font-size: 28rpx;
  font-weight: 700;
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
.mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.45);
  z-index: 100;
  display: flex;
  align-items: flex-end;
}
.sheet {
  width: 100%;
  background: #fff;
  border-radius: 24rpx 24rpx 0 0;
  padding: 32rpx;
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom));
}
.sheet-title {
  display: block;
  text-align: center;
  font-size: 30rpx;
  font-weight: 600;
  margin-bottom: 28rpx;
}
.presets {
  display: flex;
  flex-wrap: wrap;
  gap: 24rpx;
  justify-content: center;
}
.preset {
  width: 96rpx;
  height: 96rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 4rpx solid transparent;
}
.preset.active {
  border-color: #222;
}
.sheet-cancel {
  margin-top: 32rpx;
  text-align: center;
  color: #666;
  font-size: 28rpx;
  padding: 16rpx;
}
</style>
