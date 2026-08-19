<template>
  <div v-loading="loading" class="dash">
    <!-- hero：今日账房 —— 论题是"清掉待办" -->
    <el-card shadow="never" class="hero rise">
      <div class="hero-top">
        <div class="greet">
          <div class="hello">{{ greeting }}，{{ profile.shop_name || '掌柜' }}</div>
          <div class="date">{{ today }} · 账房</div>
        </div>
        <div class="seal-mark">今日待办</div>
      </div>

      <div class="duo">
        <div class="duo-item rise d1" @click="$router.push('/orders')">
          <div class="duo-label">待发货订单</div>
          <div class="duo-num num" :class="{ hot: profile.pending_ship_count > 0 }">
            {{ profile.pending_ship_count }}<span class="duo-unit">单</span>
          </div>
          <div class="duo-act">去发货 →</div>
        </div>
        <div class="duo-div"></div>
        <div class="duo-item rise d2" @click="$router.push('/refunds')">
          <div class="duo-label">待审核退款</div>
          <div class="duo-num num" :class="{ hot: profile.pending_refund_count > 0 }">
            {{ profile.pending_refund_count }}<span class="duo-unit">单</span>
          </div>
          <div class="duo-act">去审核 →</div>
        </div>
      </div>

      <!-- 次级统计：账本条（界栏分隔） -->
      <div class="ledger rise d3">
        <div class="ledger-cell" @click="$router.push('/products')">
          <span class="ledger-label">在售商品</span>
          <span class="ledger-val num">{{ profile.product_count }}<i>件</i></span>
        </div>
        <div class="ledger-cell" @click="$router.push('/chats')">
          <span class="ledger-label">客服未读</span>
          <span class="ledger-val num" :class="{ hot: chatUnread > 0 }">{{ chatUnread }}<i>条</i></span>
        </div>
        <div class="ledger-cell">
          <span class="ledger-label">订单待收货</span>
          <span class="ledger-val num">{{ profile.pending_receive_count }}<i>单</i></span>
        </div>
      </div>
    </el-card>

    <!-- 账房须知 -->
    <el-card shadow="never" class="rules rise d3">
      <template #header>
        <div class="rules-head">
          <span class="rules-title">账房须知</span>
          <span class="rules-sub">按时清账，店铺安稳</span>
        </div>
      </template>
      <div class="rules-body">
        <p>
          <span class="rule-dot"></span>退款申请<b>48 小时</b>内未审，系统<strong>自动视为同意</strong>——别让账拖过夜。
        </p>
        <p>
          <span class="rule-dot"></span>被买家<strong>催办</strong>的退款在审核列表<strong>置顶</strong>，优先清掉。
        </p>
        <p>
          <span class="rule-dot"></span>确认收到退货即<strong>自动回补库存</strong>，账实相符。
        </p>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { api } from '../api'

const loading = ref(false)
const chatUnread = ref(0)
const profile = ref({
  shop_name: '',
  product_count: 0,
  pending_ship_count: 0,
  pending_refund_count: 0,
  pending_receive_count: 0,
})

const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 12) return '早上好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

const today = computed(() => {
  const d = new Date()
  const week = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()]
  return `${d.getFullYear()}年${d.getMonth() + 1}月${d.getDate()}日 · 星期${week}`
})

onMounted(async () => {
  loading.value = true
  try {
    const resp = await api.profile()
    profile.value = { ...profile.value, ...resp.data }
    try {
      const chats = await api.chats({ page: 1, page_size: 100 })
      chatUnread.value = (chats.data?.items || []).reduce(
        (sum, s) => sum + (s.merchant_unread || 0), 0
      )
    } catch {
      chatUnread.value = 0
    }
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.dash {
  max-width: 1080px;
}

/* ---------- hero ---------- */

.hero :deep(.el-card__body) {
  padding: 26px 30px 0;
}

.hero-top {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
}

.hello {
  font-family: var(--font-display);
  font-weight: 900;
  font-size: 24px;
  color: var(--text);
}

.date {
  margin-top: 6px;
  font-size: 13px;
  color: var(--text-3);
  letter-spacing: 0.06em;
}

.seal-mark {
  writing-mode: vertical-rl; /* 竖排小印 */
  font-family: var(--font-display);
  font-weight: 600;
  font-size: 13px;
  letter-spacing: 0.3em;
  color: var(--cinnabar);
  border: 1px solid var(--cinnabar);
  border-radius: 3px;
  padding: 8px 5px;
  transform: rotate(2deg);
  opacity: 0.85;
}

/* 待办双雄 */
.duo {
  display: flex;
  align-items: stretch;
  margin-top: 22px;
}

.duo-item {
  flex: 1;
  padding: 18px 6px 14px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.15s ease;
  text-align: left;
}

.duo-item:hover {
  background: var(--paper);
}

.duo-div {
  width: 1px;
  background: var(--line); /* 界栏 */
  margin: 10px 0;
}

.duo-label {
  font-size: 13px;
  color: var(--text-2);
}

.duo-num {
  margin-top: 8px;
  font-size: 52px;
  font-weight: 700;
  line-height: 1;
  color: var(--text);
}

.duo-num.hot {
  color: var(--cinnabar);
}

.duo-unit {
  font-family: var(--font-body);
  font-style: normal;
  font-size: 14px;
  font-weight: 400;
  color: var(--text-3);
  margin-left: 6px;
}

.duo-act {
  margin-top: 10px;
  font-size: 13px;
  color: var(--cinnabar);
  opacity: 0;
  transform: translateX(-4px);
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.duo-item:hover .duo-act {
  opacity: 1;
  transform: translateX(0);
}

/* 账本条 */
.ledger {
  display: flex;
  margin-top: 18px;
  border-top: 1px solid var(--line);
}

.ledger-cell {
  flex: 1;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  padding: 16px 18px 18px 0;
  cursor: pointer;
}

.ledger-cell + .ledger-cell {
  border-left: 1px solid var(--line-soft);
  padding-left: 18px;
}

.ledger-cell:hover .ledger-val {
  color: var(--cinnabar);
}

.ledger-label {
  font-size: 13px;
  color: var(--text-2);
}

.ledger-val {
  font-size: 22px;
  font-weight: 700;
  color: var(--text);
  transition: color 0.15s ease;
}

.ledger-val.hot {
  color: var(--cinnabar);
}

.ledger-val i {
  font-style: normal;
  font-size: 12px;
  font-weight: 400;
  color: var(--text-3);
  margin-left: 4px;
}

/* ---------- 账房须知 ---------- */

.rules {
  margin-top: 16px;
}

.rules-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}

.rules-title {
  font-family: var(--font-display);
  font-weight: 600;
  font-size: 16px;
}

.rules-sub {
  font-size: 12px;
  color: var(--text-3);
  letter-spacing: 0.12em;
}

.rules-body p {
  margin: 0;
  padding: 8px 0;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-2);
  display: flex;
  align-items: baseline;
  gap: 10px;
}

.rules-body p + p {
  border-top: 1px dashed var(--line-soft); /* 账本虚线 */
}

.rule-dot {
  width: 5px;
  height: 5px;
  background: var(--cinnabar);
  border-radius: 1px;
  transform: rotate(45deg) translateY(-1px);
  flex-shrink: 0;
}

.rules-body b,
.rules-body strong {
  color: var(--cinnabar);
  font-weight: 600;
}
</style>
