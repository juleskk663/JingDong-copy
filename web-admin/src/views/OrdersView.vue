<template>
  <div class="orders-view">
    <el-card>
      <h2>订单管理</h2>
      <el-table :data="orders" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="订单ID" width="100" />
        <el-table-column label="用户" width="120">
          <template #default="{ row }">
            {{ row.user?.username || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="total_amount" label="金额" width="100">
          <template #default="{ row }">
            ¥{{ row.total_amount }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="下单时间" width="180" />
        <el-table-column prop="paid_at" label="支付时间" width="180" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getOrderList } from '../api'

const loading = ref(false)
const orders = ref([])

const statusMap = {
  pending_pay: '待付款',
  pending_ship: '待发货',
  pending_receive: '待收货',
  completed: '已完成',
  cancelled: '已取消',
}

const getStatusText = (status) => statusMap[status] || status

const getStatusTagType = (status) => {
  const typeMap = {
    pending_pay: 'warning',
    pending_ship: 'info',
    pending_receive: 'primary',
    completed: 'success',
    cancelled: 'info',
  }
  return typeMap[status] || ''
}

const loadOrders = async () => {
  loading.value = true
  try {
    const res = await getOrderList({ page: 1, page_size: 50 })
    orders.value = res.data?.items || []
  } catch (error) {
    console.error('加载订单列表失败:', error)
    // 模拟数据
    orders.value = []
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadOrders()
})
</script>

<style scoped>
h2 {
  margin-bottom: 20px;
  color: #333;
}
</style>
