<template>
  <div class="cs-view">
    <div class="pane list-pane">
      <div class="list-head">店铺客服会话</div>
      <div v-loading="listLoading" class="session-list">
        <div v-if="!sessions.length && !listLoading" class="empty">暂无用户咨询</div>
        <div
          v-for="item in sessions"
          :key="item.id"
          class="session-item"
          :class="{ active: item.id === currentId }"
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
          <div>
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
          <el-input
            v-model="draft"
            type="textarea"
            :rows="2"
            maxlength="1000"
            placeholder="输入回复，回车发送"
            @keydown.enter.exact.prevent="send"
          />
          <el-button type="primary" :loading="sending" @click="send">发送</el-button>
        </div>
      </template>
      <el-empty v-else description="从左侧选择一条用户咨询" />
    </div>
  </div>
</template>

<script setup>
import { nextTick, onMounted, onUnmounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { connectRealtime } from '../utils/realtime'

const sessions = ref([])
const listLoading = ref(false)
const currentId = ref(null)
const detail = ref(null)
const draft = ref('')
const sending = ref(false)
const msgBox = ref(null)
let timer = null
let stopRealtime = null

function senderLabel(role) {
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
}

async function openSession(id, quiet = false) {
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
  if (!text || !currentId.value || sending.value) return
  sending.value = true
  try {
    const res = await api.chatReply(currentId.value, { content: text })
    draft.value = ''
    detail.value = res.data
    scrollBottom()
    loadList()
  } catch (e) {
    ElMessage.error(e?.message || '发送失败')
    openSession(currentId.value)
  } finally {
    sending.value = false
  }
}

onMounted(() => {
  loadList()
  timer = setInterval(() => {
    loadList(false)
    if (currentId.value) openSession(currentId.value, true)
  }, 8000)
  stopRealtime = connectRealtime(localStorage.getItem('merchant_token'), (ev) => {
    if (ev.type !== 'merchant_message') return
    loadList(false)
    if (currentId.value && (!ev.session_id || ev.session_id === currentId.value)) {
      openSession(currentId.value, true)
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
.session-item:hover {
  background: #f7f8fa;
}
.session-item.active {
  background: #fcecea;
  box-shadow: inset 3px 0 0 #e1251b;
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
</style>
