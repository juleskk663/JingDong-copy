<template>
  <div>
    <el-card shadow="never">
      <div class="hint-bar">
        <span>🎁</span>
        <div>平台邀请后，为每件在售商品单独勾选可用优惠券并提交。审核通过后，用户只能用该商品勾选过的券抵扣。</div>
      </div>
      <el-table v-loading="loading" :data="rows" border stripe>
        <el-table-column prop="activity.id" label="ID" width="70" />
        <el-table-column label="活动" min-width="180">
          <template #default="{ row }">
            <div>{{ row.activity?.title }}</div>
            <div class="sub">{{ row.activity?.subtitle }}</div>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">{{ statusText(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="已选商品 / 券" min-width="280">
          <template #default="{ row }">
            <span v-if="!row.products?.length">尚未提交</span>
            <div v-for="p in row.products" :key="p.id" class="prod-line">
              <el-image
                v-if="coverMap[p.id]"
                :src="coverMap[p.id]"
                :preview-src-list="[coverMap[p.id]]"
                preview-teleported
                fit="cover"
                class="prod-thumb"
              />
              <div v-else class="prod-thumb prod-thumb-empty">无图</div>
              <span class="prod-name">{{ p.title }}</span>
              <template v-if="row.activity?.theme === 'hot'">
                <el-tag size="small" type="danger" class="mr">¥{{ p.seckill_price }}</el-tag>
                <el-tag size="small" class="mr">库存{{ p.quota }}</el-tag>
                <el-tag v-for="s in p.slots || []" :key="s" size="small" type="warning" class="mr">
                  {{ slotName(s) }}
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
        <el-table-column prop="review_note" label="平台备注" min-width="140" show-overflow-tooltip />
        <el-table-column label="操作" width="240" fixed="right">
          <template #default="{ row }">
            <el-button size="small" type="primary" @click="openEdit(row)">
              {{ enrollBtnText(row.status) }}
            </el-button>
            <el-button
              v-if="row.status === 'approved'"
              size="small"
              type="danger"
              plain
              @click="withdraw(row)"
            >
              中止参与
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!loading && !rows.length" description="暂无活动邀请" />
    </el-card>

    <el-dialog v-model="visible" :title="editTitle" :width="isHotEdit ? '980px' : '860px'">
      <p class="dialog-tip">
        {{
          isHotEdit
            ? '勾选秒杀商品，填写折后价、当日库存，并选择上午/中午/晚上场。提交后待平台审核，次日需重新申报。'
            : '勾选参与活动的在售商品，并给每件商品单独选择可用优惠券。提交后为待审核。'
        }}
      </p>
      <el-table :data="saleProducts" height="360" border>
        <el-table-column width="52">
          <template #default="{ row }">
            <el-checkbox
              :model-value="isSelected(row.id)"
              @change="(v) => toggleProduct(row.id, v)"
            />
          </template>
        </el-table-column>
        <el-table-column label="封面" width="76">
          <template #default="{ row }">
            <el-image
              v-if="row.cover_url"
              :src="fileUrl(row.cover_url)"
              :preview-src-list="[fileUrl(row.cover_url)]"
              preview-teleported
              fit="cover"
              class="prod-thumb"
            />
            <div v-else class="prod-thumb prod-thumb-empty">无图</div>
          </template>
        </el-table-column>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column prop="title" label="商品" min-width="160" show-overflow-tooltip />
        <el-table-column label="原价" width="90">
          <template #default="{ row }">¥{{ row.price }}</template>
        </el-table-column>
        <el-table-column v-if="isHotEdit" label="折后价" width="120">
          <template #default="{ row }">
            <el-input
              :model-value="seckillMap[row.id]?.seckill_price"
              :disabled="!isSelected(row.id)"
              size="small"
              @input="(v) => setSeckillField(row.id, 'seckill_price', v)"
            />
          </template>
        </el-table-column>
        <el-table-column v-if="isHotEdit" label="秒杀数量" width="110">
          <template #default="{ row }">
            <el-input
              :model-value="seckillMap[row.id]?.quota"
              :disabled="!isSelected(row.id)"
              size="small"
              @input="(v) => setSeckillField(row.id, 'quota', v)"
            />
          </template>
        </el-table-column>
        <el-table-column v-if="isHotEdit" label="场次" min-width="220">
          <template #default="{ row }">
            <el-checkbox-group
              :model-value="seckillMap[row.id]?.slots || []"
              :disabled="!isSelected(row.id)"
              @change="(v) => setSeckillField(row.id, 'slots', v)"
            >
              <el-checkbox label="morning">上午 08:00</el-checkbox>
              <el-checkbox label="noon">中午 12:00</el-checkbox>
              <el-checkbox label="evening">晚上 20:00</el-checkbox>
            </el-checkbox-group>
          </template>
        </el-table-column>
        <el-table-column v-else label="该商品可用券" min-width="320">
          <template #default="{ row }">
            <el-checkbox-group
              :model-value="couponMap[row.id] || []"
              :disabled="!isSelected(row.id)"
              @change="(v) => setCoupons(row.id, v)"
            >
              <el-checkbox v-for="c in coupons" :key="c.id" :label="c.id">
                {{ c.name }}
              </el-checkbox>
            </el-checkbox-group>
          </template>
        </el-table-column>
      </el-table>
      <template #footer>
        <el-button @click="visible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">提交审核</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, fileUrl } from '../api'

const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const visible = ref(false)
const coupons = ref([])
const saleProducts = ref([])
const currentId = ref(0)
const couponMap = ref({})
const seckillMap = ref({})
const isHotEdit = ref(false)
const editTitle = ref('报名参加活动')

// 商品 id → 封面图映射：活动接口不含 cover_url，用本店商品表补齐
const allProducts = ref([])
const coverMap = computed(() => {
  const map = {}
  allProducts.value.forEach((p) => {
    if (p.cover_url) map[p.id] = fileUrl(p.cover_url)
  })
  return map
})

const SLOT_NAMES = { morning: '上午场', noon: '中午场', evening: '晚上场' }
function slotName(s) {
  return SLOT_NAMES[s] || s
}

const statusText = (s) =>
  ({
    invited: '已邀请',
    pending: '待审核',
    approved: '已通过',
    rejected: '已驳回',
    withdrawn: '已中止',
  }[s] || s)
const statusType = (s) =>
  ({
    invited: 'info',
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    withdrawn: 'info',
  }[s] || 'info')

function enrollBtnText(status) {
  if (status === 'invited' || status === 'withdrawn') return '报名参加'
  return '修改提交'
}

function isSelected(id) {
  if (isHotEdit.value) return Object.prototype.hasOwnProperty.call(seckillMap.value, id)
  return Object.prototype.hasOwnProperty.call(couponMap.value, id)
}

function toggleProduct(id, on) {
  if (isHotEdit.value) {
    const next = { ...seckillMap.value }
    if (on) {
      if (!next[id]) next[id] = { seckill_price: '', quota: '20', slots: ['morning'] }
    } else {
      delete next[id]
    }
    seckillMap.value = next
    return
  }
  const next = { ...couponMap.value }
  if (on) {
    if (!next[id]) next[id] = []
  } else {
    delete next[id]
  }
  couponMap.value = next
}

function setCoupons(id, ids) {
  couponMap.value = { ...couponMap.value, [id]: ids }
}

function setSeckillField(id, key, value) {
  const cur = seckillMap.value[id] || { seckill_price: '', quota: '', slots: [] }
  seckillMap.value = { ...seckillMap.value, [id]: { ...cur, [key]: value } }
}

async function load() {
  loading.value = true
  try {
    const [res, productsRes] = await Promise.all([
      api.activities(),
      api.products({ page_size: 100 }), // 全部（含下架）：已报名商品可能已下架，也要能显示图
    ])
    rows.value = res.data || []
    allProducts.value = productsRes.data?.items || []
  } finally {
    loading.value = false
  }
}

async function openEdit(row) {
  currentId.value = row.activity_id
  isHotEdit.value = row.activity?.theme === 'hot'
  editTitle.value = `${row.activity?.title || '活动'} · 报名`
  const [detail, productsRes] = await Promise.all([
    api.activityDetail(row.activity_id),
    api.products({ status: 'on_sale', page_size: 100 }),
  ])
  coupons.value = detail.data?.coupons || []
  saleProducts.value = productsRes.data?.items || []
  const items = detail.data?.enrollment?.items || []
  if (isHotEdit.value) {
    const map = {}
    items.forEach((it) => {
      if (!it.product_id) return
      map[it.product_id] = {
        seckill_price: it.seckill_price || '',
        quota: it.quota || 20,
        slots: it.slots?.length ? [...it.slots] : ['morning'],
      }
    })
    seckillMap.value = map
    couponMap.value = {}
  } else {
    const map = {}
    items.forEach((it) => {
      if (it.product_id) map[it.product_id] = [...(it.coupon_ids || [])]
    })
    couponMap.value = map
    seckillMap.value = {}
  }
  visible.value = true
}

async function submit() {
  if (isHotEdit.value) {
    const items = Object.entries(seckillMap.value).map(([pid, row]) => ({
      product_id: Number(pid),
      seckill_price: Number(row.seckill_price),
      quota: Number(row.quota),
      slots: row.slots || [],
    }))
    if (!items.length) {
      ElMessage.warning('请选择参与秒杀的在售商品')
      return
    }
    if (items.some((it) => !it.seckill_price || it.quota < 1 || !it.slots.length)) {
      ElMessage.warning('请为每件商品填写折后价、数量并选择场次')
      return
    }
    saving.value = true
    try {
      await api.enrollActivity(currentId.value, { items })
      ElMessage.success('已提交，等待平台审核')
      visible.value = false
      load()
    } finally {
      saving.value = false
    }
    return
  }
  const items = Object.entries(couponMap.value).map(([pid, cids]) => ({
    product_id: Number(pid),
    coupon_ids: cids || [],
  }))
  if (!items.length) {
    ElMessage.warning('请选择参与活动的在售商品')
    return
  }
  if (items.some((it) => !it.coupon_ids.length)) {
    ElMessage.warning('每件参与商品都需要至少勾选一张优惠券')
    return
  }
  saving.value = true
  try {
    await api.enrollActivity(currentId.value, { items })
    ElMessage.success('已提交，等待平台审核')
    visible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function withdraw(row) {
  try {
    await ElMessageBox.confirm(
      '中止后，本店已申报商品将立即退出该活动会场，再次参与需重新申报并经平台审核。',
      '中止参与活动',
      { type: 'warning', confirmButtonText: '确认中止', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await api.withdrawActivity(row.activity_id)
    ElMessage.success('已中止参与')
    load()
  } catch (e) {
    // toast handled
  }
}

onMounted(load)
</script>

<style scoped>
.hint, .dialog-tip {
  color: #666;
  font-size: 13px;
  margin: 0 0 12px;
}
.sub {
  color: #909399;
  font-size: 12px;
}
.mr {
  margin: 0 6px 6px 0;
}
.prod-line {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 6px;
  font-size: 13px;
}
.prod-name {
  max-width: 260px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.prod-thumb {
  width: 40px;
  height: 40px;
  border-radius: 4px;
  display: block;
  flex-shrink: 0;
}
.prod-thumb-empty {
  background: #f5f7fa;
  color: var(--text-3, #c0c4cc);
  font-size: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
