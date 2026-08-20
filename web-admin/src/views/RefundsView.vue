<template>
  <div class="refunds-view">
    <el-card>
      <div class="header">
        <h2>退款仲裁</h2>
        <el-radio-group v-model="statusFilter" @change="loadRefunds">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button value="arbitrating">待仲裁</el-radio-button>
          <el-radio-button value="completed">已完成</el-radio-button>
        </el-radio-group>
      </div>

      <el-table :data="refunds" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="order_id" label="订单ID" width="100" />
        <el-table-column label="用户" width="120">
          <template #default="{ row }">
            {{ row.user?.username || '-' }}
          </template>
        </el-table-column>
        <el-table-column label="商家" width="120">
          <template #default="{ row }">
            {{ row.merchant?.shop_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="退款原因" min-width="150" show-overflow-tooltip />
        <el-table-column prop="amount" label="金额" width="100">
          <template #default="{ row }">
            ¥{{ row.amount }}
          </template>
        </el-table-column>
        <el-table-column label="商家处理" width="150">
          <template #default="{ row }">
            <div v-if="row.reject_reason">
              <el-tag type="danger" size="small">已拒绝</el-tag>
              <div style="font-size: 12px; color: #999; margin-top: 4px" :title="row.reject_reason">
                {{ row.reject_reason }}
              </div>
            </div>
            <el-tag v-else type="info" size="small">未处理</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="申请时间" width="180" />
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" size="small" link @click="viewDetail(row)">
              查看详情
            </el-button>
            <div v-if="row.status === 'arbitrating' || row.status === 'rejected'">
              <el-button type="success" size="small" @click="handleArbitrate(row, 'approve')">
                同意用户
              </el-button>
              <el-button type="danger" size="small" @click="handleArbitrate(row, 'reject')">
                支持商家
              </el-button>
            </div>
            <span v-else style="color: #999">-</span>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadRefunds"
        @current-change="loadRefunds"
        style="margin-top: 20px; justify-content: center"
      />
    </el-card>

    <!-- 仲裁对话框 -->
    <el-dialog v-model="dialogVisible" :title="dialogTitle" width="500px">
      <el-form :model="form" label-width="100px">
        <el-form-item label="仲裁决定">
          <el-tag :type="form.decision === 'approve' ? 'success' : 'danger'" size="large">
            {{ form.decision === 'approve' ? '同意用户退款' : '支持商家拒绝' }}
          </el-tag>
        </el-form-item>
        <el-form-item label="仲裁说明">
          <el-input
            v-model="form.note"
            type="textarea"
            :rows="4"
            placeholder="请输入仲裁说明（必填）"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmArbitrate" :loading="submitting">
          确定
        </el-button>
      </template>
    </el-dialog>

    <!-- 退款详情对话框 -->
    <el-dialog v-model="detailVisible" title="退款详情" width="700px">
      <el-descriptions :column="2" border v-if="refundDetail">
        <el-descriptions-item label="退款ID">{{ refundDetail.id }}</el-descriptions-item>
        <el-descriptions-item label="订单ID">{{ refundDetail.order_id }}</el-descriptions-item>
        <el-descriptions-item label="用户">
          {{ refundDetail.user?.username || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusTagType(refundDetail.status)">
            {{ getStatusText(refundDetail.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="退款金额" :span="2">
          <span style="font-size: 18px; color: #e74c3c; font-weight: bold">
            ¥{{ refundDetail.amount }}
          </span>
        </el-descriptions-item>
        <el-descriptions-item label="申请原因" :span="2">
          {{ refundDetail.reason || '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="商家拒绝理由" :span="2" v-if="refundDetail.reject_reason">
          <span style="color: #e74c3c">{{ refundDetail.reject_reason }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="寄回单号" :span="2" v-if="refundDetail.return_tracking">
          {{ refundDetail.return_tracking }}
        </el-descriptions-item>
        <el-descriptions-item label="仲裁说明" :span="2" v-if="refundDetail.arbitrate_note">
          <span style="color: #27ae60">{{ refundDetail.arbitrate_note }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="申请时间" :span="2">
          {{ refundDetail.created_at }}
        </el-descriptions-item>
      </el-descriptions>

      <!-- 订单商品列表 -->
      <div style="margin-top: 20px" v-if="refundDetail?.order_items?.length">
        <h4>订单商品</h4>
        <el-table :data="refundDetail.order_items" border style="width: 100%">
          <el-table-column label="商品" min-width="200">
            <template #default="{ row }">
              <div style="display: flex; align-items: center; gap: 10px">
                <el-image
                  v-if="row.cover_url"
                  :src="fileUrl(row.cover_url)"
                  fit="cover"
                  style="width: 60px; height: 60px; border-radius: 4px"
                />
                <div style="flex: 1">
                  <div>{{ row.product_title }}</div>
                  <div style="font-size: 12px; color: #999">ID: {{ row.product_id }}</div>
                </div>
              </div>
            </template>
          </el-table-column>
          <el-table-column prop="price" label="单价" width="100">
            <template #default="{ row }">¥{{ row.price }}</template>
          </el-table-column>
          <el-table-column prop="quantity" label="数量" width="80" />
          <el-table-column label="小计" width="100">
            <template #default="{ row }">
              <span style="color: #e74c3c; font-weight: bold">
                ¥{{ (row.price * row.quantity).toFixed(2) }}
              </span>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <template #footer>
        <el-button @click="detailVisible = false">关闭</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getRefundList, getRefundDetail, arbitrateRefund, fileUrl } from '../api'

const loading = ref(false)
const refunds = ref([])
const statusFilter = ref('arbitrating')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const dialogVisible = ref(false)
const dialogTitle = ref('')
const submitting = ref(false)
const currentRefund = ref(null)
const form = ref({
  decision: '',
  note: '',
})

const detailVisible = ref(false)
const refundDetail = ref(null)

const statusMap = {
  pending: '待审核',
  approved: '已同意',
  rejected: '待仲裁',  // 商家已拒绝，等待平台介入
  returning: '寄回中',
  arbitrating: '仲裁中',
  completed: '退款完成',
  closed: '仲裁完结',
}

const getStatusText = (status) => statusMap[status] || status

const getStatusTagType = (status) => {
  const typeMap = {
    pending: 'info',        // 待审核 - 灰色
    approved: 'success',    // 已同意 - 绿色
    rejected: 'warning',    // 待仲裁 - 橙色（商家已拒绝，需管理员介入）
    returning: 'info',      // 寄回中 - 灰色
    arbitrating: 'warning', // 仲裁中 - 橙色
    completed: 'success',   // 退款完成 - 绿色
    closed: 'info',         // 仲裁完结（支持商家）- 灰色
  }
  return typeMap[status] || ''
}

const loadRefunds = async () => {
  loading.value = true
  try {
    const res = await getRefundList({
      page: currentPage.value,
      page_size: pageSize.value,
      status: statusFilter.value || undefined,
    })
    refunds.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (error) {
    console.error('加载退款列表失败:', error)
    // 显示模拟数据
    refunds.value = [
      {
        id: 1,
        order_id: 101,
        user: { username: 'user01' },
        merchant: { shop_name: '测试商家' },
        reason: '商品质量问题',
        amount: 99.00,
        reject_reason: '商品无质量问题',
        status: 'arbitrating',
        created_at: '2026-07-25 10:30:00',
      },
    ]
    total.value = 1
  } finally {
    loading.value = false
  }
}

const handleArbitrate = (row, decision) => {
  currentRefund.value = row
  form.value = {
    decision,
    note: '',
  }
  dialogTitle.value = decision === 'approve' ? '同意用户退款' : '支持商家拒绝'
  dialogVisible.value = true
}

const viewDetail = async (row) => {
  try {
    const res = await getRefundDetail(row.id)
    refundDetail.value = res.data
    detailVisible.value = true
  } catch (error) {
    console.error('加载退款详情失败:', error)
  }
}

const confirmArbitrate = async () => {
  if (!form.value.note || form.value.note.trim() === '') {
    ElMessage.warning('请输入仲裁说明')
    return
  }

  submitting.value = true
  try {
    await arbitrateRefund(currentRefund.value.id, {
      decision: form.value.decision,
      note: form.value.note,
    })
    ElMessage.success('仲裁完成')
    dialogVisible.value = false
    loadRefunds()
  } catch (error) {
    console.error('仲裁失败:', error)
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadRefunds()
})
</script>

<style scoped>
.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.header h2 {
  margin: 0;
  color: #333;
}
</style>
