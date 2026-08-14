<template>
  <div class="merchants-view">
    <el-card>
      <h2>商家管理</h2>
      <el-table :data="merchants" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="账号" width="150" />
        <el-table-column prop="shop_name" label="店铺名称" min-width="150" />
        <el-table-column prop="contact_phone" label="联系电话" width="150" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'">
              {{ row.is_active ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="入驻时间" width="180" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getMerchantList } from '../api'

const loading = ref(false)
const merchants = ref([])

const loadMerchants = async () => {
  loading.value = true
  try {
    const res = await getMerchantList()
    merchants.value = res.data?.items || []
  } catch (error) {
    console.error('加载商家列表失败:', error)
    // 模拟数据
    merchants.value = [
      {
        id: 11,
        username: 'merchant01',
        shop_name: '测试商家1',
        contact_phone: '13800138000',
        is_active: true,
        created_at: '2026-01-10 09:00:00',
      },
    ]
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadMerchants()
})
</script>

<style scoped>
h2 {
  margin-bottom: 20px;
  color: #333;
}
</style>
