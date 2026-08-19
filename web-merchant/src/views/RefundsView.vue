<template>
  <el-card shadow="never">
    <div class="hint-bar">
      <span>⏰</span>
      <div>
        审核时效：48 小时未审核的退款将被系统<strong>自动同意</strong>；被<strong>催办</strong>的申请已置顶，请优先处理。
        确认收货后系统将<strong>自动回补本店库存</strong>。
      </div>
    </div>

    <el-tabs v-model="activeStatus" @tab-change="load(1)">
      <el-tab-pane label="全部" name="" />
      <el-tab-pane label="待审核" name="pending" />
      <el-tab-pane label="待用户寄回" name="approved" />
      <el-tab-pane label="待确认收货" name="returning" />
      <el-tab-pane label="已拒绝" name="rejected" />
      <el-tab-pane label="仲裁中" name="arbitrating" />
      <el-tab-pane label="退款完成" name="completed" />
    </el-tabs>

    <el-table v-loading="loading" :data="rows" border stripe :row-class-name="rowClass">
      <el-table-column prop="id" label="退款号" width="90" />
      <el-table-column prop="order_id" label="订单号" width="90" />
      <el-table-column prop="buyer_nickname" label="买家" width="110" />
      <el-table-column label="订单金额" width="110">
        <template #default="{ row }"><span class="amount num">¥{{ row.order_amount }}</span></template>
      </el-table-column>
      <el-table-column label="申请理由" min-width="160" show-overflow-tooltip>
        <template #default="{ row }">
          <div>{{ row.reason || '（未填写）' }}</div>
          <div v-if="row.status === 'rejected' && row.reject_reason" class="reject">
            拒绝理由：{{ row.reject_reason }}
          </div>
          <div v-if="row.return_tracking" class="tracking">物流单号：{{ row.return_tracking }}</div>
        </template>
      </el-table-column>
      <el-table-column label="申请时间" width="165">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="催办" width="80">
        <template #default="{ row }">
          <el-tag v-if="row.urged_at" type="danger" size="small">已催办</el-tag>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
      <el-table-column label="状态" width="110">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="220" fixed="right">
        <template #default="{ row }">
          <template v-if="row.status === 'pending'">
            <el-button size="small" type="success" @click="approve(row)">同意</el-button>
            <el-button size="small" type="danger" @click="openReject(row)">拒绝</el-button>
          </template>
          <el-button v-else-if="row.status === 'returning'" size="small" type="primary"
            @click="confirmReturn(row)">确认收货并退款</el-button>
          <span v-else class="muted">—</span>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination class="pager" layout="total, prev, pager, next" :total="total"
      :page-size="pageSize" :current-page="page" @current-change="load" />

    <el-dialog v-model="rejectVisible" title="拒绝退款申请" width="480px">
      <el-alert type="error" :closable="false" show-icon class="mb"
        title="拒绝理由将展示给用户；用户不服可进一步申请平台客服介入仲裁。" />
      <el-form ref="rejectRef" :model="rejectForm" :rules="rejectRules">
        <el-form-item prop="reason">
          <el-input v-model="rejectForm.reason" type="textarea" :rows="3"
            placeholder="请填写拒绝理由（必填，如：商品无质量问题 / 已过退换期）" maxlength="500" show-word-limit />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button type="danger" :loading="acting" @click="doReject">确认拒绝</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'

const loading = ref(false)
const acting = ref(false)
const rows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 10
const activeStatus = ref('')

const rejectVisible = ref(false)
const rejectRef = ref()
const rejecting = ref(null)
const rejectForm = reactive({ reason: '' })
const rejectRules = {
  reason: [{ required: true, message: '拒绝理由必填，将展示给用户', trigger: 'blur' }],
}

const STATUS = {
  pending: { text: '待审核', tag: 'warning' },
  approved: { text: '待用户寄回', tag: 'primary' },
  returning: { text: '待确认收货', tag: 'primary' },
  rejected: { text: '已拒绝', tag: 'danger' },
  arbitrating: { text: '仲裁中', tag: 'danger' },
  completed: { text: '退款完成', tag: 'success' },
  closed: { text: '仲裁完结', tag: 'info' },
}
const statusText = (s) => STATUS[s]?.text || s
const statusTag = (s) => STATUS[s]?.tag || 'info'

// 催办单整行高亮，配合后端"催办优先"排序
const rowClass = ({ row }) => (row.urged_at && row.status === 'pending' ? 'urged-row' : '')

function formatTime(t) {
  return t ? new Date(t).toLocaleString('zh-CN', { hour12: false }) : ''
}

async function load(p) {
  if (p) page.value = p
  loading.value = true
  try {
    const resp = await api.refunds({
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

async function approve(row) {
  await ElMessageBox.confirm(
    `同意退款申请 #${row.id}？同意后买家将寄回商品，请在收到退货后及时确认。`,
    '同意退款',
    { type: 'warning', confirmButtonText: '同意退款' }
  )
  await api.approveRefund(row.id)
  ElMessage.success('已同意退款，等待买家寄回')
  load()
}

function openReject(row) {
  rejecting.value = row
  rejectForm.reason = ''
  rejectVisible.value = true
}

async function doReject() {
  await rejectRef.value.validate()
  acting.value = true
  try {
    await api.rejectRefund(rejecting.value.id, rejectForm.reason)
    ElMessage.success('已拒绝该退款申请')
    rejectVisible.value = false
    load()
  } finally {
    acting.value = false
  }
}

async function confirmReturn(row) {
  await ElMessageBox.confirm(
    `确认已收到买家寄回的商品（物流单号：${row.return_tracking || '无'}）？确认后退款完成，不可撤销。`,
    '确认收货并退款',
    { type: 'warning', confirmButtonText: '确认退款' }
  )
  await api.confirmReturn(row.id)
  ElMessage.success('退款已完成')
  load()
}

onMounted(() => load(1))
</script>

<style scoped>
.tip { margin-bottom: 12px; }
.amount { color: var(--brand-red); font-weight: 700; } /* 退款以朱计 */
.reject { color: #f56c6c; font-size: 12px; }
.tracking { color: #409eff; font-size: 12px; }
.muted { color: #c0c4cc; }
.mb { margin-bottom: 12px; }
.pager { margin-top: 16px; justify-content: flex-end; }
:deep(.urged-row) { background: #fef0f0; }
</style>
