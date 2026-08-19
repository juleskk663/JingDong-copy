<template>
  <div class="login-wrap">
    <div class="ink-pane">
      <div class="brand-row">
        <div class="seal">商</div>
        <div class="brand-name">商家后台</div>
      </div>

      <div class="motto">
        <div class="motto-main">把店开好<br />把账算清</div>
        <div class="motto-sub">商品 · 订单 · 退款 · 活动 · 客服，一处打理</div>
      </div>

      <div class="ink-foot">
        <div class="demo-chip">演示账号 merchant01 / 123456</div>
        <div class="copyright">JingDong-copy · 电商系统课程设计</div>
      </div>
    </div>

    <div class="form-pane">
      <el-card class="login-card" shadow="never">
        <h2 class="title">商家登录</h2>
        <p class="subtitle">进店开工，今日账不过夜</p>
        <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="submit">
          <el-form-item prop="username">
            <el-input v-model="form.username" placeholder="商家账号（如 merchant01）" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input v-model="form.password" type="password" show-password placeholder="密码"
              :prefix-icon="Lock" />
          </el-form-item>
          <el-button class="submit" type="primary" size="large" :loading="loading" @click="submit">
            登 录
          </el-button>
        </el-form>
        <p class="tip">仅商家账号可登录；用户 / 管理员账号将被拒绝</p>
      </el-card>
    </div>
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
  height: 100vh;
  display: flex;
}

/* ---------- 左：墨板 ---------- */

.ink-pane {
  flex: 1.15;
  background: var(--ink);
  color: #f2efe8;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 48px 56px;
  position: relative;
  overflow: hidden;
}

/* 界栏装饰：账本边线 */
.ink-pane::before {
  content: '';
  position: absolute;
  inset: 18px;
  border: 1px solid rgba(156, 122, 46, 0.28); /* 描金框 */
  border-radius: 4px;
  pointer-events: none;
}

/* 右下角淡印章水印 */
.ink-pane::after {
  content: '账';
  position: absolute;
  right: 34px;
  bottom: 22px;
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 200px;
  line-height: 1;
  color: rgba(200, 22, 35, 0.1);
  pointer-events: none;
}

.brand-row {
  display: flex;
  align-items: center;
  gap: 14px;
  position: relative;
  z-index: 1;
}

.seal {
  width: 52px;
  height: 52px;
  border-radius: 5px;
  background: var(--cinnabar);
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.2), 0 4px 14px rgba(200, 22, 35, 0.35);
  transform: rotate(-3deg);
}

.brand-name {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 22px;
  letter-spacing: 0.28em;
}

.motto {
  position: relative;
  z-index: 1;
}

.motto-main {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 42px;
  line-height: 1.5;
  letter-spacing: 0.06em;
}

.motto-sub {
  margin-top: 18px;
  font-size: 14px;
  color: rgba(242, 239, 232, 0.66);
  letter-spacing: 0.1em;
}

.ink-foot {
  position: relative;
  z-index: 1;
}

.demo-chip {
  display: inline-block;
  border: 1px solid rgba(156, 122, 46, 0.55);
  color: #cdb87e;
  border-radius: 3px;
  padding: 6px 14px;
  font-size: 13px;
  letter-spacing: 0.08em;
}

.copyright {
  margin-top: 14px;
  font-size: 12px;
  color: rgba(242, 239, 232, 0.38);
}

/* ---------- 右：瓷白表单 ---------- */

.form-pane {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--paper);
}

.login-card {
  width: 400px;
  border-radius: 8px;
  padding: 12px 8px;
}

.title {
  font-family: var(--font-display);
  font-weight: 900;
  text-align: center;
  margin: 8px 0 4px;
  font-size: 24px;
}

.subtitle {
  text-align: center;
  color: var(--text-3);
  font-size: 13px;
  margin: 0 0 24px;
  letter-spacing: 0.1em;
}

.submit {
  width: 100%;
  margin-top: 4px;
  font-family: var(--font-display);
  font-weight: 600;
  letter-spacing: 0.4em;
  text-indent: 0.4em;
}

.tip {
  text-align: center;
  color: var(--text-3);
  font-size: 12px;
  margin: 16px 0 4px;
}

@media (max-width: 768px) {
  .ink-pane {
    display: none;
  }
}
</style>
