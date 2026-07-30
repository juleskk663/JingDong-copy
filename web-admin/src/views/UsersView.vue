<template>
  <div class="users-view">
    <el-card>
      <div class="header">
        <h2>用户管理</h2>
        <el-input
          v-model="searchKeyword"
          placeholder="搜索用户名"
          style="width: 300px"
          clearable
          @clear="loadUsers"
          @keyup.enter="loadUsers"
        >
          <template #append>
            <el-button :icon="Search" @click="loadUsers" />
          </template>
        </el-input>
      </div>

      <el-table :data="users" style="width: 100%" v-loading="loading">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="username" label="用户名" width="150" />
        <el-table-column prop="role" label="角色" width="120">
          <template #default="{ row }">
            <el-tag :type="getRoleTagType(row.role)">
              {{ getRoleText(row.role) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="注册时间" width="180" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_active ? 'success' : 'danger'">
              {{ row.is_active ? '正常' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button
              v-if="row.is_active"
              type="danger"
              size="small"
              @click="handleDisable(row)"
            >
              禁用
            </el-button>
            <el-button v-else type="success" size="small" @click="handleEnable(row)">
              启用
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadUsers"
        @current-change="loadUsers"
        style="margin-top: 20px; justify-content: center"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getUserList, updateUserStatus } from '../api'

const loading = ref(false)
const users = ref([])
const searchKeyword = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const roleMap = {
  user: '用户',
  merchant: '商家',
  cs: '客服',
  biz_admin: '业务管理员',
  tech_admin: '技术管理员',
}

const getRoleText = (role) => roleMap[role] || role

const getRoleTagType = (role) => {
  const typeMap = {
    user: '',
    merchant: 'warning',
    cs: 'success',
    biz_admin: 'danger',
    tech_admin: 'danger',
  }
  return typeMap[role] || ''
}

const loadUsers = async () => {
  loading.value = true
  try {
    const res = await getUserList({
      page: currentPage.value,
      page_size: pageSize.value,
      keyword: searchKeyword.value || undefined,
    })
    users.value = res.data?.items || []
    total.value = res.data?.total || 0
  } catch (error) {
    console.error('加载用户列表失败:', error)
    // 显示模拟数据
    users.value = [
      {
        id: 1,
        username: 'user01',
        role: 'user',
        is_active: true,
        created_at: '2026-01-15 10:30:00',
      },
      {
        id: 11,
        username: 'merchant01',
        role: 'merchant',
        is_active: true,
        created_at: '2026-01-10 09:00:00',
      },
    ]
    total.value = 2
  } finally {
    loading.value = false
  }
}

const handleDisable = (row) => {
  ElMessageBox.confirm(`确定要禁用用户 ${row.username} 吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  })
    .then(async () => {
      try {
        await updateUserStatus(row.id, { is_active: false })
        ElMessage.success('禁用成功')
        loadUsers()
      } catch (error) {
        console.error('禁用失败:', error)
      }
    })
    .catch(() => {})
}

const handleEnable = (row) => {
  ElMessageBox.confirm(`确定要启用用户 ${row.username} 吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'info',
  })
    .then(async () => {
      try {
        await updateUserStatus(row.id, { is_active: true })
        ElMessage.success('启用成功')
        loadUsers()
      } catch (error) {
        console.error('启用失败:', error)
      }
    })
    .catch(() => {})
}

onMounted(() => {
  loadUsers()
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
