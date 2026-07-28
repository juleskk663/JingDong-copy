<template>
  <div class="login-wrap">
    <el-card class="login-card">
      <h2 class="title">商家后台登录</h2>
      <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="submit">
        <el-form-item prop="username">
          <el-input v-model="form.username" placeholder="商家账号（如 merchant01）" :prefix-icon="User" />
        </el-form-item>
        <el-form-item prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="密码" :prefix-icon="Lock" />
        </el-form-item>
        <el-button class="submit" type="primary" size="large" :loading="loading" @click="submit">
          登 录
        </el-button>
      </el-form>
      <p class="tip">仅商家账号可登录；用户/管理员账号将被拒绝</p>
    </el-card>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { User, Lock } from '@element-plus/icons-vue'
import { api, saveAuth } from '../api'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
}

async function submit() {
  await formRef.value.validate()
  loading.value = true
  try {
    const resp = await api.login(form.username, form.password)
    if (resp.data?.user?.role !== 'merchant') {
      ElMessage.error('该账号不是商家账号，无法登录商家后台')
      return
    }
    saveAuth(resp.data.access_token, resp.data.user)
    ElMessage.success('登录成功')
    router.push('/')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.login-wrap {
  height: 100vh; display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, #1f2d3d 0%, #2b4c7e 100%);
}
.login-card { width: 400px; border-radius: 10px; }
.title { text-align: center; margin: 8px 0 24px; }
.submit { width: 100%; }
.tip { text-align: center; color: #909399; font-size: 12px; margin-bottom: 0; }
</style>
