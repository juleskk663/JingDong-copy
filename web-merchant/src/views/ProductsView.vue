<template>
  <div>
    <el-card shadow="never">
      <div class="toolbar">
        <el-input v-model="query.keyword" placeholder="按商品标题搜索" clearable style="width: 220px"
          @keyup.enter="load(1)" />
        <el-select v-model="query.status" placeholder="全部状态" clearable style="width: 140px">
          <el-option label="在售" value="on_sale" />
          <el-option label="已下架" value="off_sale" />
        </el-select>
        <el-button type="primary" @click="load(1)">查询</el-button>
        <div class="spacer"></div>
        <el-button type="success" :icon="Plus" @click="openEdit()">新建商品</el-button>
      </div>

      <el-table v-loading="loading" :data="rows" border stripe>
        <el-table-column prop="id" label="ID" width="70" />
        <el-table-column label="封面" width="86">
          <template #default="{ row }">
            <el-image
              v-if="row.cover_url"
              :src="fileUrl(row.cover_url)"
              :preview-src-list="[fileUrl(row.cover_url)]"
              preview-teleported
              fit="cover"
              class="thumb"
            />
            <div v-else class="thumb thumb-empty">无图</div>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="商品标题" min-width="200" show-overflow-tooltip />
        <el-table-column label="价格" width="110">
          <template #default="{ row }">
            <span class="price num">¥{{ row.price }}</span>
            <del v-if="row.original_price" class="orig num">¥{{ row.original_price }}</del>
          </template>
        </el-table-column>
        <el-table-column prop="stock" label="库存" width="90">
          <template #default="{ row }">
            <span :class="{ 'low-stock': row.stock < 10 }">{{ row.stock }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="province" label="发货地" width="90" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'on_sale' ? 'success' : 'info'">
              {{ row.status === 'on_sale' ? '在售' : '已下架' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <el-button size="small" @click="openEdit(row)">编辑</el-button>
            <el-button v-if="row.status === 'on_sale'" size="small" type="warning"
              @click="toggleStatus(row, 'off_sale')">下架</el-button>
            <el-button v-else size="small" type="success"
              @click="toggleStatus(row, 'on_sale')">上架</el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination class="pager" layout="total, prev, pager, next" :total="total"
        :page-size="query.page_size" :current-page="query.page" @current-change="load" />
      <el-empty v-if="!loading && !rows.length" description="暂无商品，点击右上角新建" :image-size="80" />
    </el-card>

    <el-dialog v-model="dialogVisible" :title="editing ? '编辑商品' : '新建商品'" width="560px">
      <el-form ref="editRef" :model="editForm" :rules="editRules" label-width="90px">
        <el-form-item label="标题" prop="title">
          <el-input v-model="editForm.title" maxlength="200" show-word-limit />
        </el-form-item>
        <el-form-item label="分类" prop="category_id">
          <el-select v-model="editForm.category_id" style="width: 100%">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="editForm.desc" type="textarea" :rows="2" maxlength="500" />
        </el-form-item>
        <el-form-item label="价格" prop="price">
          <el-input-number v-model="editForm.price" :min="0.01" :precision="2" />
        </el-form-item>
        <el-form-item label="原价">
          <el-input-number v-model="editForm.original_price" :min="0" :precision="2" />
        </el-form-item>
        <el-form-item label="库存" prop="stock">
          <el-input-number v-model="editForm.stock" :min="0" :precision="0" />
        </el-form-item>
        <el-form-item label="发货地" prop="province">
          <el-select v-model="editForm.province" placeholder="请选择发货省份" style="width: 100%" filterable>
            <el-option v-for="p in PROVINCES" :key="p" :label="p" :value="p" />
          </el-select>
        </el-form-item>
        <el-form-item label="封面图" prop="cover_url">
          <div class="cover-edit">
            <el-input v-model="editForm.cover_url"
              placeholder="必填：图片外链 URL（https://...）或本站上传路径（/uploads/...）">
              <template #append>
                <el-image
                  v-if="editForm.cover_url"
                  :src="fileUrl(editForm.cover_url)"
                  fit="cover"
                  class="mini-preview"
                >
                  <template #error>
                    <span class="mini-error">无法加载</span>
                  </template>
                </el-image>
              </template>
            </el-input>
            <el-image
              v-if="editForm.cover_url"
              :src="fileUrl(editForm.cover_url)"
              fit="contain"
              class="big-preview"
            >
              <template #error>
                <div class="big-error">图片加载失败，请检查 URL 是否可访问</div>
              </template>
            </el-image>
            <div class="cover-tip">用户端将以方形裁切展示（aspectFill），建议正方形图片</div>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="save">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { api, fileUrl } from '../api'

const loading = ref(false)
const saving = ref(false)
const rows = ref([])
const total = ref(0)
const categories = ref([])
const query = reactive({ keyword: '', status: '', page: 1, page_size: 10 })

const dialogVisible = ref(false)
const editing = ref(null)
const editRef = ref()
const PROVINCES = [
  '北京', '上海', '广东', '浙江', '江苏', '山东', '四川', '湖北', '湖南',
  '河南', '河北', '福建', '安徽', '辽宁', '陕西', '重庆', '天津', '江西',
  '云南', '广西', '山西', '黑龙江', '吉林', '贵州', '海南', '甘肃', '内蒙古',
  '新疆', '宁夏', '青海', '西藏',
]

const editForm = reactive({
  title: '', category_id: null, desc: '', price: 1, original_price: null, stock: 0, cover_url: '', province: '广东',
})
const editRules = {
  title: [{ required: true, message: '请输入商品标题', trigger: 'blur' }],
  category_id: [{ required: true, message: '请选择分类', trigger: 'change' }],
  price: [{ required: true, message: '请输入价格', trigger: 'blur' }],
  stock: [{ required: true, message: '请输入库存', trigger: 'blur' }],
  province: [{ required: true, message: '请选择发货地', trigger: 'change' }],
  cover_url: [
    { required: true, message: '封面图必填：填写图片 URL 或本站上传路径', trigger: 'blur' },
    {
      validator: (rule, value, callback) => {
        const v = (value || '').trim()
        if (!v) return callback()
        if (/^https?:\/\/\S+$/i.test(v) || v.startsWith('/uploads/')) return callback()
        callback(new Error('须为 http(s) 外链或 /uploads/ 开头的本站路径'))
      },
      trigger: 'blur',
    },
  ],
}

async function load(page) {
  if (page) query.page = page
  loading.value = true
  try {
    const resp = await api.products({
      keyword: query.keyword || undefined,
      status: query.status || undefined,
      page: query.page,
      page_size: query.page_size,
    })
    rows.value = resp.data.items
    total.value = resp.data.total
  } finally {
    loading.value = false
  }
}

function openEdit(row) {
  editing.value = row || null
  if (row) {
    Object.assign(editForm, {
      title: row.title, category_id: row.category_id, desc: row.desc,
      price: Number(row.price), original_price: row.original_price ? Number(row.original_price) : null,
      stock: row.stock, cover_url: row.cover_url, province: row.province || '广东',
    })
  } else {
    Object.assign(editForm, {
      title: '', category_id: categories.value[0]?.id ?? null, desc: '',
      price: 1, original_price: null, stock: 0, cover_url: '', province: '广东',
    })
  }
  dialogVisible.value = true
}

async function save() {
  await editRef.value.validate()
  saving.value = true
  try {
    const body = {
      title: editForm.title, category_id: editForm.category_id, desc: editForm.desc,
      price: editForm.price.toFixed(2),
      original_price: editForm.original_price ? editForm.original_price.toFixed(2) : null,
      stock: editForm.stock, cover_url: editForm.cover_url, province: editForm.province,
    }
    if (editing.value) {
      await api.updateProduct(editing.value.id, body)
      ElMessage.success('商品已更新')
    } else {
      await api.createProduct(body)
      ElMessage.success('商品已创建并上架')
    }
    dialogVisible.value = false
    load()
  } finally {
    saving.value = false
  }
}

async function toggleStatus(row, status) {
  const action = status === 'on_sale' ? '上架' : '下架'
  await ElMessageBox.confirm(
    status === 'off_sale'
      ? `下架后「${row.title}」将不在用户端展示，确定下架吗？`
      : `确定重新上架「${row.title}」吗？`,
    `${action}确认`,
    { type: 'warning' }
  )
  await api.updateProduct(row.id, { status })
  ElMessage.success(`已${action}`)
  load()
}

onMounted(async () => {
  const resp = await api.categories()
  categories.value = resp.data
  load(1)
})
</script>

<style scoped>
.toolbar { display: flex; gap: 12px; margin-bottom: 16px; }
.price { color: var(--brand-red); font-weight: 700; margin-right: 6px; }
.orig { color: var(--text-3); font-size: 12px; }
.low-stock { color: #e6a23c; font-weight: 600; }
.pager { margin-top: 16px; justify-content: flex-end; }
.thumb { width: 56px; height: 56px; border-radius: 4px; display: block; }
.thumb-empty {
  background: #f5f7fa; color: #c0c4cc; font-size: 12px;
  display: flex; align-items: center; justify-content: center;
}
.cover-edit { width: 100%; }
.mini-preview { width: 40px; height: 40px; border-radius: 4px; }
.mini-error { font-size: 10px; color: #f56c6c; }
.big-preview {
  width: 100%; height: 180px; margin-top: 8px;
  border-radius: 6px; background: #f5f7fa;
  border: 1px dashed #dcdfe6;
}
.big-error {
  width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
  color: #f56c6c; font-size: 13px; text-align: center; padding: 0 12px;
}
.cover-tip { color: #909399; font-size: 12px; margin-top: 6px; }
</style>
