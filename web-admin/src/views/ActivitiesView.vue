<template>
  <div>
    <el-card>
      <h2>活动列表</h2>
      <el-table :data="activities" v-loading="loading" highlight-current-row @row-click="onActivityClick">
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="title" label="活动" min-width="160" />
        <el-table-column prop="subtitle" label="副标题" min-width="180" show-overflow-tooltip />
        <el-table-column label="状态" width="90">
          <template #default="{ row }">
            <el-tag :type="row.status === 'online' ? 'success' : 'info'">
              {{ row.status === 'online' ? '上线' : row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="invited" label="已邀请" width="80" />
        <el-table-column prop="pending" label="待审核" width="80" />
        <el-table-column prop="approved" label="已通过" width="80" />
        <el-table-column prop="rejected" label="已驳回" width="80" />
        <el-table-column label="操作" width="160" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click.stop="openInvite(row)">邀请商家</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card style="margin-top: 16px">
      <div class="enroll-head">
        <h2>商家报名</h2>
        <div class="enroll-actions">
          <el-input
            v-model="merchantKeyword"
            placeholder="搜索商家名称"
            clearable
            style="width: 220px"
          />
          <el-button @click="loadEnrollments">刷新</el-button>
        </div>
      </div>
      <el-radio-group v-model="activityFilter" class="filter" size="small">
        <el-radio-button label="all">全部</el-radio-button>
        <el-radio-button v-for="a in activities" :key="a.id" :label="a.id">
          {{ a.title }}
        </el-radio-button>
      </el-radio-group>
      <el-table :data="filteredEnrollments" v-loading="detailLoading">
        <el-table-column label="活动" min-width="140">
          <template #default="{ row }">
            <el-tag type="warning">{{ row.activity_title || '活动' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="shop_name" label="店铺" min-width="120" />
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="报名商品 / 可用券" min-width="320">
          <template #default="{ row }">
            <span v-if="!row.products?.length">—</span>
            <div v-for="p in row.products" :key="p.id" class="prod-line">
              <span>{{ p.title }}</span>
              <template v-if="row.activity_theme === 'hot'">
                <el-tag size="small" type="danger" class="mr">折后¥{{ p.seckill_price }}</el-tag>
                <el-tag size="small" class="mr">剩{{ Math.max(0, (p.quota || 0) - (p.sold_qty || 0)) }}/{{ p.quota }}</el-tag>
                <el-tag v-for="s in p.slots || []" :key="s" size="small" type="warning" class="mr">
                  {{ { morning: '上午场', noon: '中午场', evening: '晚上场' }[s] || s }}
                </el-tag>
              </template>
              <el-tag
                v-for="name in p.coupon_names || []"
                :key="name"
                size="small"
                type="danger"
                class="mr"
              >
                {{ name }}
              </el-tag>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="review_note" label="审核备注" min-width="140" show-overflow-tooltip />
        <el-table-column label="操作" width="180" fixed="right">
          <template #default="{ row }">
            <template v-if="row.status === 'pending'">
              <el-button size="small" type="success" @click="review(row, 'approve')">通过</el-button>
              <el-button size="small" type="danger" @click="review(row, 'reject')">驳回</el-button>
            </template>
            <span v-else class="muted">—</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog v-model="inviteVisible" title="邀请商家参与活动" width="520px">
      <el-checkbox-group v-model="inviteIds">
        <div v-for="m in inviteCandidates" :key="m.merchant_id" class="invite-row">
          <el-checkbox :label="m.merchant_id" :disabled="!m.merchant_id">
            {{ m.shop_name || m.username }}（{{ m.username }}）
          </el-checkbox>
        </div>
      </el-checkbox-group>
      <el-empty v-if="!inviteCandidates.length" description="暂无可邀请商家" />
      <template #footer>
        <el-button @click="inviteVisible = false">取消</el-button>
        <el-button type="primary" :loading="inviting" @click="submitInvite">发送邀请</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getActivityList,
  getActivityEnrollments,
  getMerchantList,
  inviteActivityMerchants,
  reviewActivityEnrollment,
} from '../api'

const loading = ref(false)
const detailLoading = ref(false)
const activities = ref([])
const enrollments = ref([])
const activityFilter = ref('all')
const merchantKeyword = ref('')
const inviteVisible = ref(false)
const inviteIds = ref([])
const inviteCandidates = ref([])
const inviting = ref(false)
const inviteActivityId = ref(0)

const statusText = (s) =>
  ({ invited: '已邀请', pending: '待审核', approved: '已通过', rejected: '已驳回', withdrawn: '已中止' }[s] || s)
const statusType = (s) =>
  ({ invited: 'info', pending: 'warning', approved: 'success', rejected: 'danger', withdrawn: 'info' }[s] || 'info')

const filteredEnrollments = computed(() => {
  let rows = enrollments.value || []
  if (activityFilter.value !== 'all') {
    rows = rows.filter((e) => e.activity_id === activityFilter.value)
  }
  const kw = merchantKeyword.value.trim().toLowerCase()
  if (!kw) return rows
  return rows.filter((e) => (e.shop_name || '').toLowerCase().includes(kw))
})

async function loadList() {
  loading.value = true
  try {
    const res = await getActivityList()
    activities.value = res.data || []
  } finally {
    loading.value = false
  }
}

async function loadEnrollments() {
  detailLoading.value = true
  try {
    const res = await getActivityEnrollments()
    enrollments.value = res.data || []
  } finally {
    detailLoading.value = false
  }
}

function onActivityClick(row) {
  activityFilter.value = row.id
}

async function openInvite(row) {
  inviteActivityId.value = row.id
  activityFilter.value = row.id
  const enrolled = new Set(
    (enrollments.value || [])
      .filter((e) => e.activity_id === row.id)
      .map((e) => e.merchant_id)
  )
  const res = await getMerchantList({ page_size: 100 })
  inviteCandidates.value = (res.data?.items || []).filter(
    (m) => m.merchant_id && !enrolled.has(m.merchant_id)
  )
  inviteIds.value = []
  inviteVisible.value = true
}

async function submitInvite() {
  if (!inviteIds.value.length) {
    ElMessage.warning('请选择商家')
    return
  }
  inviting.value = true
  try {
    await inviteActivityMerchants(inviteActivityId.value, { merchant_ids: inviteIds.value })
    ElMessage.success('邀请已发送')
    inviteVisible.value = false
    await loadList()
    await loadEnrollments()
  } finally {
    inviting.value = false
  }
}

async function review(row, action) {
  const isReject = action === 'reject'
  let note = ''
  if (isReject) {
    const { value } = await ElMessageBox.prompt('请填写驳回原因（可空）', '驳回报名', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputPlaceholder: '例如：商品与活动主题不符',
    }).catch(() => ({ value: null }))
    if (value === null) return
    note = value || ''
  } else {
    try {
      await ElMessageBox.confirm('通过后，该店所选商品将出现在用户端活动会场。', '审核通过', {
        type: 'success',
      })
    } catch {
      return
    }
  }
  await reviewActivityEnrollment(row.activity_id, row.id, { action, note })
  ElMessage.success(isReject ? '已驳回' : '已通过')
  await loadList()
  await loadEnrollments()
}

onMounted(async () => {
  await loadList()
  await loadEnrollments()
})
</script>

<style scoped>
h2 {
  margin: 0 0 16px;
  color: #333;
}
.enroll-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}
.enroll-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}
.filter {
  margin-bottom: 12px;
}
.prod-line {
  margin-bottom: 6px;
  font-size: 13px;
}
.mr {
  margin: 0 6px 6px 0;
}
.invite-row {
  margin-bottom: 8px;
}
.muted {
  color: #bbb;
}
</style>
