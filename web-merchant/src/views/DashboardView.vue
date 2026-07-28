<template>
  <div v-loading="loading">
    <el-row :gutter="16">
      <el-col :span="8">
        <el-card shadow="hover">
          <el-statistic title="在售/全部商品" :value="profile.product_count" suffix="件" />
          <el-button class="link" text type="primary" @click="$router.push('/products')">进入商品管理 →</el-button>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" :class="{ warn: profile.pending_ship_count > 0 }">
          <el-statistic title="待发货订单" :value="profile.pending_ship_count" suffix="单" />
          <el-button class="link" text type="primary" @click="$router.push('/orders')">去发货 →</el-button>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" :class="{ warn: profile.pending_refund_count > 0 }">
          <el-statistic title="待审核退款" :value="profile.pending_refund_count" suffix="单" />
          <el-button class="link" text type="primary" @click="$router.push('/refunds')">去审核 →</el-button>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="mt" shadow="never">
      <template #header>退款处理时效提醒</template>
      <p class="text">
        退款申请提交后 <b>48 小时</b>内未审核将被系统自动视为「同意退款」。
        被用户<strong class="danger">催办</strong>的退款单会在审核列表中置顶显示，请优先处理。
      </p>
    </el-card>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { api } from '../api'

const loading = ref(false)
const profile = ref({ shop_name: '', product_count: 0, pending_ship_count: 0, pending_refund_count: 0 })

onMounted(async () => {
  loading.value = true
  try {
    const resp = await api.profile()
    profile.value = resp.data
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.mt { margin-top: 16px; }
.link { margin-top: 8px; padding: 0; }
.warn :deep(.el-statistic__number) { color: #e6a23c; }
.text { margin: 0; color: #606266; line-height: 1.8; }
.danger { color: #f56c6c; }
</style>
