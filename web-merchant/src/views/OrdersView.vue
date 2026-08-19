<template>
  <el-card shadow="never">
    <el-tabs v-model="activeStatus" @tab-change="load(1)">
      <el-tab-pane label="全部" name="" />
      <el-tab-pane label="待付款" name="pending_pay" />
      <el-tab-pane label="待发货" name="pending_ship" />
      <el-tab-pane label="待收货" name="pending_receive" />
      <el-tab-pane label="已完成" name="completed" />
    </el-tabs>

    <el-table v-loading="loading" :data="rows" border stripe>
      <el-table-column type="expand">
        <template #default="{ row }">
          <div class="items">
            <div v-for="item in row.items" :key="item.id" class="item-row">
              <span class="item-title">{{ item.product_title }}</span>
              <span>¥{{ item.price }} × {{ item.quantity }}</span>
            </div>
            <p class="hint">仅展示本店商品明细；订单可能包含其他店铺商品（整单发货）。</p>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="id" label="订单号" width="90" />
      <el-table-column prop="buyer_nickname" label="买家" width="120" />
      <el-table-column label="金额" width="110">
        <template #default="{ row }"><span class="amount num">¥{{ row.total_amount }}</span></template>
      </el-table-column>
      <el-table-column prop="address" label="收货地址" min-width="180" show-overflow-tooltip />
      <el-table-column label="下单时间" width="170">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button v-if="row.status === 'pending_ship'" size="small" type="primary"
            @click="ship(row)">发货</el-button>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <template #empty>
        <el-empty description="暂无订单" :image-size="80" />
      </template>
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total"
      :page-size="pageSize" :current-page="page" @current-change="load" />
  </el-card>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'

const loading = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const activeStatus = ref('')

const STATUS = {
  pending_pay: { text: '待付款', tag: 'info' },
  pending_ship: { text: '待发货', tag: 'warning' },
  pending_receive: { text: '待收货', tag: 'primary' },
  completed: { text: '已完成', tag: 'success' },
  cancelled: { text: '已取消', tag: 'danger' },
}
const statusText = (s) => STATUS[s]?.text || s
const statusTag = (s) => STATUS[s]?.tag || 'info'

function formatTime(t) {
  return t ? new Date(t).toLocaleString('zh-CN', { hour12: false }) : ''
}

async function load(p) {
  if (p) page.value = p
  loading.value = true
  try {
    const resp = await api.orders({
      status: activeStatus.value || undefined,
      page: page.value,
      page_size: pageSize,
    })
    rows.value = resp.data.items
    total.value = resp.data.total
  } finally {
    loading.value = false
  }
}

async function ship(row) {
  await ElMessageBox.confirm(
    `确认订单 #${row.id} 发货？发货后订单进入「待收货」，等待买家确认。`,
    '发货确认',
    { type: 'warning', confirmButtonText: '确认发货' }
  )
  await api.shipOrder(row.id)
  ElMessage.success(`订单 #${row.id} 已发货`)
  load()
}

onMounted(() => load(1))
</script>

<style scoped>
.amount { color: var(--brass); font-weight: 700; } /* 营收以金计 */
.items { padding: 8px 24px; }
.item-row { display: flex; justify-content: space-between; max-width: 520px; line-height: 2; }
.item-title { color: #303133; }
.hint { color: #909399; font-size: 12px; }
.muted { color: #c0c4cc; }
.pager { margin-top: 16px; justify-content: flex-end; }
</style>
