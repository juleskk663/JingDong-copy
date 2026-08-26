<template>
  <div class="cs-view">
    <div class="pane list-pane">
      <div class="list-head">客服消息</div>
      <div v-loading="listLoading" class="session-list">
        <!-- 官方客服入口（置顶） -->
        <div
          class="session-item official"
          :class="{ active: currentType === 'official' }"
          @click="openOfficial"
        >
          <div class="item-top">
            <span class="name">🛡️ 官方客服</span>
            <el-badge v-if="officialUnread" :value="officialUnread" />
          </div>
          <div class="preview">
            {{ officialPreview || '有问题咨询平台官方客服' }}
          </div>
          <div class="meta">
            <span class="time">{{ officialTime }}</span>
            <el-tag v-if="officialStatus" size="small" :type="officialStatus === 'human' ? 'warning' : 'info'">
              {{ officialStatus === 'human' ? '人工客服' : officialStatus === 'bot' ? '智能客服' : '已结束' }}
            </el-tag>
          </div>
        </div>
        
        <div class="divider">用户咨询</div>
        
        <div v-if="!sessions.length && !listLoading" class="empty">暂无用户咨询</div>
        <div
          v-for="item in sessions"
          :key="item.id"
          class="session-item"
          :class="{ active: currentType === 'user' && item.id === currentId }"
          @click="openSession(item.id)"
        >
          <div class="item-top">
            <span class="name">{{ item.nickname || item.username }}</span>
            <el-badge v-if="item.merchant_unread" :value="item.merchant_unread" />
          </div>
          <div class="preview">{{ item.last_preview || '暂无消息' }}</div>
          <div class="meta">
            <span class="time">{{ item.last_message_at }}</span>
          </div>
        </div>
      </div>
    </div>

    <div class="pane chat-pane">
      <template v-if="detail">
        <div class="chat-head">
          <div v-if="currentType === 'official'">
            <strong>🛡️ 官方客服</strong>
            <span class="uid">平台支持</span>
          </div>
          <div v-else>
            <strong>{{ detail.nickname || detail.username }}</strong>
            <span class="uid">账号 {{ detail.username }}</span>
          </div>
        </div>
        <div ref="msgBox" class="msg-box">
          <div
            v-for="m in detail.messages || []"
            :key="m.id"
            class="msg"
            :class="m.sender_role"
          >
            <div class="bubble">
              <div class="who">{{ senderLabel(m.sender_role) }}</div>
              <div class="text">{{ m.content }}</div>
              <div class="time">{{ m.created_at }}</div>
            </div>
          </div>
        </div>
        <div class="composer">
          <div v-if="currentType === 'official' && detail.status === 'closed'" class="closed-tip">
            <el-alert type="info" :closable="false">
              对话已结束。
              <el-button type="primary" link @click="startNewOfficial">开启新对话</el-button>
            </el-alert>
          </div>
          <template v-else>
            <el-button v-if="currentType === 'official'" circle @click="showOrderMenu = true">
              <el-icon><Plus /></el-icon>
            </el-button>
            <el-input
              v-model="draft"
              type="textarea"
              :rows="2"
              maxlength="1000"
              :placeholder="currentType === 'official' ? '输入消息,回车发送（输入「转人工」可联系人工客服）' : '输入回复，回车发送'"
              @keydown.enter.exact.prevent="send"
            />
            <el-button type="primary" :loading="sending" @click="send">发送</el-button>
          </template>
        </div>
      </template>
      <el-empty v-else description="从左侧选择一条会话" />
    </div>

    <!-- 订单咨询弹窗 -->
    <el-dialog v-model="showOrderMenu" title="异常订单咨询" width="600px">
      <div v-loading="loadingOrders" class="order-list">
        <el-empty v-if="!abnormalOrders.length && !loadingOrders" description="暂无异常订单" />
        <div v-for="order in abnormalOrders" :key="order.id" class="order-card" @click="sendOrderInfo(order)">
          <div class="order-header">
            <span class="order-no">订单号：{{ order.order_no }}</span>
            <el-tag :type="getOrderTagType(order.status)" size="small">{{ getOrderStatusText(order.status) }}</el-tag>
          </div>
          <div class="order-content">
            <div v-for="item in order.items" :key="item.id" class="product-item">
              <el-image :src="fileUrl(item.product_cover)" fit="cover" class="product-img" />
              <div class="product-info">
                <div class="product-name">{{ item.product_name }}</div>
                <div class="product-meta">¥{{ item.price }} × {{ item.quantity }}</div>
              </div>
            </div>
          </div>
          <div class="order-footer">
            <span class="total">订单金额：¥{{ order.total_amount }}</span>
            <el-button type="primary" size="small" link>选择此订单</el-button>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { api, fileUrl } from '../api'
import { connectRealtime } from '../utils/realtime'

const sessions = ref([])
const listLoading = ref(false)
const currentId = ref(null)
const currentType = ref(null) // 'official' | 'user'
const detail = ref(null)
const draft = ref('')
const sending = ref(false)
const msgBox = ref(null)
const showOrderMenu = ref(false)
const abnormalOrders = ref([])
const loadingOrders = ref(false)

// 官方客服状态
const officialUnread = ref(0)
const officialPreview = ref('')
const officialTime = ref('')
const officialStatus = ref('bot')
const officialSessionId = ref(null)

let timer = null
let stopRealtime = null

function senderLabel(role) {
  if (currentType.value === 'official') {
    return { user: '我', merchant: '我', cs: '客服', bot: '智能客服' }[role] || role
  }
  return { user: '用户', merchant: '商家', bot: '自动回复' }[role] || role
}

function scrollBottom() {
  nextTick(() => {
    const el = msgBox.value
    if (el) el.scrollTop = el.scrollHeight
  })
}

async function loadList(showLoading = true) {
  if (showLoading) listLoading.value = true
  try {
    const res = await api.chats({ page: 1, page_size: 50 })
    sessions.value = res.data?.items || []
  } catch (e) {
    sessions.value = []
  } finally {
    listLoading.value = false
  }
  // 同时加载官方客服状态
  try {
    const csRes = await api.csSession()
    if (csRes.data && csRes.data.id) {
      officialSessionId.value = csRes.data.id
      officialStatus.value = csRes.data.status
      officialPreview.value = csRes.data.last_preview || ''
      officialTime.value = csRes.data.last_message_at || ''
      officialUnread.value = csRes.data.user_unread || 0
    } else {
      officialSessionId.value = null
      officialStatus.value = null
      officialPreview.value = '有问题咨询平台官方客服'
      officialTime.value = ''
      officialUnread.value = 0
    }
  } catch (e) {
    console.error('加载官方客服状态失败:', e)
  }
}

async function openOfficial() {
  currentType.value = 'official'
  currentId.value = null
  try {
    // 获取或创建官方客服会话
    const res = officialSessionId.value
      ? await api.csDetail(officialSessionId.value)
      : await api.csStart()
    officialSessionId.value = res.data.id
    detail.value = res.data
    officialUnread.value = 0
    scrollBottom()
  } catch (e) {
    ElMessage.error(e?.message || '加载失败')
    detail.value = null
  }
}

async function startNewOfficial() {
  try {
    const res = await api.csStart()
    officialSessionId.value = res.data.id
    detail.value = res.data
    officialStatus.value = res.data.status
    scrollBottom()
  } catch (e) {
    ElMessage.error(e?.message || '创建会话失败')
  }
}

async function openSession(id, quiet = false) {
  currentType.value = 'user'
  currentId.value = id
  try {
    const res = await api.chatDetail(id)
    const prevLen = detail.value?.messages?.length || 0
    detail.value = res.data
    if (!quiet || (res.data.messages || []).length !== prevLen) {
      scrollBottom()
    }
    loadList(false)
  } catch (e) {
    detail.value = null
  }
}

async function send() {
  const text = draft.value.trim()
  if (!text || sending.value) return
  
  sending.value = true
  try {
    if (currentType.value === 'official') {
      // 发送到官方客服
      if (!officialSessionId.value) {
        ElMessage.error('会话不存在，请重新打开')
        return
      }
      const res = await api.csSend(officialSessionId.value, { content: text })
      draft.value = ''
      detail.value = res.data
      officialStatus.value = res.data.status
      scrollBottom()
      loadList(false)
    } else {
      // 发送到用户
      if (!currentId.value) return
      const res = await api.chatReply(currentId.value, { content: text })
      draft.value = ''
      detail.value = res.data
      scrollBottom()
      loadList()
    }
  } catch (e) {
    ElMessage.error(e?.message || '发送失败')
    if (currentType.value === 'official' && officialSessionId.value) {
      openOfficial()
    } else if (currentId.value) {
      openSession(currentId.value)
    }
  } finally {
    sending.value = false
  }
}

function getOrderStatusText(status) {
  const map = {
    pending: '待付款',
    paid: '待发货',
    shipped: '待收货',
    completed: '已完成',
    refunding: '退款中',
    refunded: '已退款',
    cancelled: '已取消',
  }
  return map[status] || status
}

function getOrderTagType(status) {
  const map = {
    pending: 'warning',
    paid: 'primary',
    shipped: 'info',
    completed: 'success',
    refunding: 'danger',
    refunded: 'info',
    cancelled: 'info',
  }
  return map[status] || 'info'
}

async function loadAbnormalOrders() {
  loadingOrders.value = true
  try {
    // 加载异常订单：退款中 + 待发货超过2天
    const res = await api.get('/merchant/orders', { params: { page: 1, page_size: 50 } })
    const allOrders = res.data?.items || []
    // 筛选异常订单：refunding 状态的订单
    abnormalOrders.value = allOrders.filter(order => 
      order.status === 'refunding' || order.status === 'paid'
    )
  } catch (e) {
    ElMessage.error('加载订单失败')
    abnormalOrders.value = []
  } finally {
    loadingOrders.value = false
  }
}

async function sendOrderInfo(order) {
  showOrderMenu.value = false
  const products = order.items.map(item => `${item.product_name} x${item.quantity}`).join('、')
  const text = `【异常订单咨询】\n订单号：${order.order_no}\n商品：${products}\n状态：${getOrderStatusText(order.status)}\n金额：¥${order.total_amount}\n\n需要协助处理该订单问题`
  
  draft.value = text
  // 自动发送
  setTimeout(() => send(), 300)
}

// 监听订单弹窗打开，加载异常订单
watch(showOrderMenu, (val) => {
  if (val) {
    loadAbnormalOrders()
  }
})

onMounted(() => {
  loadList()
  timer = setInterval(() => {
    loadList(false)
    if (currentType.value === 'user' && currentId.value) {
      openSession(currentId.value, true)
    } else if (currentType.value === 'official' && officialSessionId.value) {
      api.csDetail(officialSessionId.value).then(res => {
        const prevLen = detail.value?.messages?.length || 0
        detail.value = res.data
        if ((res.data.messages || []).length !== prevLen) {
          scrollBottom()
        }
      }).catch(() => {})
    }
  }, 8000)
  stopRealtime = connectRealtime(localStorage.getItem('merchant_token'), (ev) => {
    if (ev.type === 'merchant_message') {
      loadList(false)
      if (currentType.value === 'user' && currentId.value && (!ev.session_id || ev.session_id === currentId.value)) {
        openSession(currentId.value, true)
      }
    } else if (ev.type === 'cs_message') {
      loadList(false)
      if (currentType.value === 'official' && officialSessionId.value) {
        api.csDetail(officialSessionId.value).then(res => {
          detail.value = res.data
          scrollBottom()
        }).catch(() => {})
      }
    }
  })
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
  if (stopRealtime) stopRealtime()
})
</script>

<style scoped>
.cs-view {
  display: flex;
  gap: 16px;
  height: calc(100vh - 120px);
  min-height: 520px;
}
.pane {
  background: #fff;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.list-pane {
  width: 340px;
  flex-shrink: 0;
}
.chat-pane {
  flex: 1;
  min-width: 0;
}
.list-head {
  padding: 16px;
  border-bottom: 1px solid #f0f0f0;
  font-weight: 600;
}
.session-list {
  flex: 1;
  overflow-y: auto;
}
.empty {
  color: #999;
  text-align: center;
  padding: 48px 0;
}
.session-item {
  padding: 14px 16px;
  border-bottom: 1px solid #f5f5f5;
  cursor: pointer;
}
.session-item.official {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
  border-bottom: 2px solid #5568d3;
  font-weight: 500;
}
.session-item.official .name {
  color: #fff;
}
.session-item.official .preview,
.session-item.official .time {
  color: rgba(255, 255, 255, 0.9);
}
.session-item:hover {
  background: #f7f8fa;
}
.session-item.official:hover {
  background: linear-gradient(135deg, #5568d3 0%, #6a3d8f 100%);
}
.session-item.active {
  background: #fcecea;
  box-shadow: inset 3px 0 0 #e1251b;
}
.session-item.official.active {
  background: linear-gradient(135deg, #5568d3 0%, #6a3d8f 100%);
  box-shadow: inset 3px 0 0 #fff;
}
.divider {
  padding: 10px 16px;
  font-size: 12px;
  color: #999;
  background: #fafafa;
  border-bottom: 1px solid #f0f0f0;
  font-weight: 600;
}
.item-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.name {
  font-weight: 600;
  color: #222;
}
.preview {
  margin-top: 6px;
  font-size: 13px;
  color: #666;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.meta {
  margin-top: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.time {
  font-size: 12px;
  color: #bbb;
}
.chat-head {
  padding: 16px 20px;
  border-bottom: 1px solid #f0f0f0;
}
.uid {
  margin-left: 10px;
  color: #999;
  font-size: 13px;
}
.msg-box {
  flex: 1;
  overflow-y: auto;
  padding: 16px 20px;
  background: #f7f8fa;
}
.msg {
  margin-bottom: 12px;
  display: flex;
}
.msg.user {
  justify-content: flex-end;
}
.msg.merchant {
  justify-content: flex-start;
}
.bubble {
  max-width: 70%;
  background: #fff;
  border-radius: 8px;
  padding: 10px 12px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.04);
}
.msg.user .bubble {
  background: #e1251b;
  color: #fff;
}
.msg.merchant .bubble {
  background: #4e5561;
  color: #fff;
}
.who {
  font-size: 12px;
  opacity: 0.8;
  margin-bottom: 4px;
}
.text {
  font-size: 14px;
  line-height: 1.5;
  white-space: pre-wrap;
  word-break: break-word;
}
.msg .time {
  margin-top: 6px;
  color: inherit;
  opacity: 0.7;
}
.composer {
  padding: 12px 16px;
  border-top: 1px solid #f0f0f0;
  display: flex;
  gap: 12px;
  align-items: flex-end;
}
.closed-tip {
  width: 100%;
  padding: 8px 0;
}

.order-list {
  max-height: 500px;
  overflow-y: auto;
}
.order-card {
  border: 1px solid #f0f0f0;
  border-radius: 8px;
  padding: 16px;
  margin-bottom: 12px;
  cursor: pointer;
  transition: all 0.2s;
}
.order-card:hover {
  border-color: #e1251b;
  box-shadow: 0 2px 8px rgba(225, 37, 27, 0.1);
}
.order-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f5f5f5;
}
.order-no {
  font-size: 13px;
  color: #666;
}
.order-content {
  margin-bottom: 12px;
}
.product-item {
  display: flex;
  gap: 12px;
  margin-bottom: 8px;
}
.product-img {
  width: 60px;
  height: 60px;
  border-radius: 4px;
  flex-shrink: 0;
}
.product-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}
.product-name {
  font-size: 14px;
  color: #333;
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.product-meta {
  font-size: 12px;
  color: #999;
}
.order-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 12px;
  border-top: 1px solid #f5f5f5;
}
.total {
  font-size: 14px;
  color: #e1251b;
  font-weight: 600;
}
</style>
