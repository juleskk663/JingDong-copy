<template>
  <div class="dashboard">
    <h1>数据看板</h1>
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #409eff">
            <el-icon :size="32"><User /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.userCount || 0 }}</div>
            <div class="stat-label">用户总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #67c23a">
            <el-icon :size="32"><Shop /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.merchantCount || 0 }}</div>
            <div class="stat-label">商家总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #e6a23c">
            <el-icon :size="32"><ShoppingCart /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.orderCount || 0 }}</div>
            <div class="stat-label">订单总数</div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-icon" style="background: #f56c6c">
            <el-icon :size="32"><Ticket /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ stats.refundCount || 0 }}</div>
            <div class="stat-label">待仲裁退款</div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="chart-card">
      <h3>近期趋势</h3>
      <p style="color: #999; text-align: center; padding: 60px 0">
        图表功能待实现（可使用 ECharts）
      </p>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { getDashboardStats } from '../api'

const stats = ref({
  userCount: 0,
  merchantCount: 0,
  orderCount: 0,
  refundCount: 0,
})

const loadStats = async () => {
  try {
    const res = await getDashboardStats()
    stats.value = res.data || {}
  } catch (error) {
    console.error('加载统计数据失败:', error)
    // 显示模拟数据
    stats.value = {
      userCount: 158,
      merchantCount: 12,
      orderCount: 423,
      refundCount: 3,
    }
  }
}

onMounted(() => {
  loadStats()
})
</script>

<style scoped>
.dashboard h1 {
  margin-bottom: 24px;
  color: #333;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  display: flex;
  align-items: center;
  padding: 20px;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  margin-right: 16px;
}

.stat-content {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #333;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 14px;
  color: #666;
}

.chart-card {
  margin-top: 20px;
}

.chart-card h3 {
  margin-bottom: 16px;
  color: #333;
}
</style>
