<template>
  <view class="page" :class="{ newuser: isNewuser, hot: isHot, signin: isSignin }">
    <view class="hero">
      <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
        <view class="nav-back" @tap="goBack">‹</view>
        <text class="nav-title">{{ detail.title || '活动会场' }}</text>
        <text class="nav-rule" @tap="showRules">规则</text>
      </view>

      <image
        v-if="coverSrc"
        class="hero-img"
        :src="coverSrc"
        :mode="isSignin ? 'widthFix' : 'aspectFill'"
        @tap="onHeroTap"
      />
      <view v-if="isNewuser" class="hero-mask" />

      <view v-if="isHot" class="hero-spacer hot-spacer" />
      <view v-else-if="isSignin" class="hero-spacer signin-spacer" />
      <view v-else-if="!isNewuser" class="balance">
        <text class="bal-label">我的金币</text>
        <view class="bal-row">
          <text class="bal-num">{{ detail.coins || 0 }}</text>
          <text class="bal-unit">金币</text>
        </view>
        <text class="bal-hint">连续签到 {{ streakText }} · 整点限量兑券</text>
        <view class="bal-bar">
          <view class="bal-bar-in" :style="{ width: streakPct }" />
        </view>
      </view>
      <view v-else class="hero-spacer" />
    </view>

    <view v-if="isNewuser" class="card stages">
      <view class="card-head row">
        <view>
          <text class="card-title">新人3单礼 限时加赠</text>
          <text class="card-sub">{{ newcomerSub }}</text>
        </view>
      </view>
      <view v-if="newcomer.reason === 'too_old'" class="ban">
        仅限注册未满一个月的用户参加
      </view>
      <view v-else-if="newcomer.reason === 'login'" class="ban">
        登录后领取新人专享券
      </view>
      <view v-else-if="newcomer.stopped" class="ban">
        本阶段超时未下单，后续优惠券已停止发放
      </view>
      <view class="stage-row">
        <view
          v-for="s in stages"
          :key="s.stage"
          class="stage-col"
          :class="s.status"
        >
          <text class="s-tag">{{ s.hint }}</text>
          <text class="s-off">¥{{ Number(s.discount_amount).toFixed(0) }}</text>
          <text class="s-min">无门槛立减</text>
          <view class="s-btn" @tap="onStageTap(s)">{{ stageBtn(s) }}</view>
        </view>
      </view>
      <view class="stage-progress">
        <view v-for="s in stages" :key="'p' + s.stage" class="p-item">
          <text class="p-icon">{{ stageIcon(s) }}</text>
          <text class="p-text">{{ stageProgress(s) }}</text>
        </view>
      </view>
    </view>

    <view v-if="isHot" class="seckill-board">
      <view class="slot-bar">
        <view
          v-for="s in seckillSlots"
          :key="s.key"
          class="slot-item"
          :class="{ on: selectedSlot === s.key, live: s.status === 'live' }"
          @tap="switchSlot(s.key)"
        >
          <text class="slot-time">{{ s.label }}</text>
          <text class="slot-state">{{ slotStateText(s) }}</text>
          <text v-if="s.status === 'live'" class="slot-cd">{{ countdown }}</text>
        </view>
      </view>
      <view class="sk-list">
        <view v-for="item in products" :key="item.id" class="sk-card">
          <view class="sk-img" @tap="goDetail(item.id)">
            <image v-if="item.cover_url" class="sk-cover" :src="fileUrl(item.cover_url)" mode="aspectFill" />
            <view v-else class="sk-ph" />
            <view class="sk-badge">秒杀专享 {{ countdownShort }}</view>
          </view>
          <view class="sk-info">
            <view class="sk-tags">
              <text class="sk-tag">限时秒杀</text>
              <text class="sk-tag sub">官方补贴</text>
            </view>
            <text class="sk-title" @tap="goDetail(item.id)">{{ item.title }}</text>
            <text class="sk-stock">已抢{{ item.grabbed_pct || 0 }}% · 剩余 {{ item.remain_qty }}</text>
            <view class="sk-bar">
              <view class="sk-bar-in" :style="{ width: (item.grabbed_pct || 0) + '%' }" />
            </view>
            <view class="sk-price-row">
              <view>
                <text class="sk-off">官方立减 ¥{{ Number(item.official_discount || 0).toFixed(0) }}</text>
                <view class="sk-pay">
                  <text class="sk-yen">¥</text>
                  <text class="sk-num">{{ item.seckill_price }}</text>
                  <text class="sk-origin">¥{{ item.original_price }}</text>
                </view>
              </view>
              <view
                class="sk-btn"
                :class="seckillBtnClass(item)"
                @tap.stop="onSeckillTap(item)"
              >
                {{ seckillBtnText(item) }}
              </view>
            </view>
          </view>
        </view>
        <view v-if="!products.length" class="empty">本场暂无秒杀商品</view>
      </view>
    </view>

    <view v-if="isSignin" class="coin-strip">
      <view class="coin-left">
        <text class="coin-label">我的金币</text>
        <view class="coin-row">
          <text class="coin-num">{{ detail.coins || 0 }}</text>
          <text class="coin-unit">金币</text>
        </view>
      </view>
      <view class="coin-right">
        <text class="coin-hint">连续签到 {{ streakText }}</text>
        <text class="coin-sub">整点限量兑券</text>
        <view class="bal-bar">
          <view class="bal-bar-in" :style="{ width: streakPct }" />
        </view>
      </view>
    </view>

    <view v-if="!isNewuser && !isHot" class="card checkin">
      <view class="card-head">
        <text class="card-title">累计签到奖励（{{ checkedCount }}/7）</text>
        <text class="card-sub">每日一次，连续 7 天大奖</text>
      </view>
      <scroll-view scroll-x class="day-scroll" :show-scrollbar="false">
        <view class="day-row">
          <view
            v-for="d in detail.days || []"
            :key="d.day"
            class="day-item"
            :class="d.status"
          >
            <text class="day-coins">+{{ d.coins }}</text>
            <text class="day-label">{{ dayLabel(d) }}</text>
          </view>
        </view>
      </scroll-view>
      <view
        class="checkin-btn"
        :class="{ disabled: checking || detail.checked_today }"
        @tap="onCheckin"
      >
        {{ detail.checked_today ? '今日已签到' : checking ? '签到中...' : '立即签到' }}
      </view>
    </view>

    <view v-if="!isNewuser && !isHot" class="card coupons">
      <view class="card-head">
        <text class="card-title">金币兑券 · 整点限量</text>
        <text class="card-sub">本场剩余至 {{ hourLabel }} · {{ countdown }} 后刷新</text>
      </view>
      <scroll-view scroll-x class="coupon-scroll" :show-scrollbar="false">
        <view class="coupon-row">
          <view
            v-for="c in detail.coupons || []"
            :key="c.id"
            class="coupon-card"
            :class="{ sold: c.sold_out }"
          >
            <view v-if="c.sold_out" class="sold-mask">已抢完</view>
            <text class="c-kind">{{ c.kind_label }}</text>
            <text class="c-off">¥{{ Number(c.discount_amount).toFixed(0) }}</text>
            <text class="c-min">{{ minText(c) }}</text>
            <text class="c-stock">本小时剩 {{ c.remaining }}/{{ c.stock_per_hour }}</text>
            <view
              class="c-btn"
              :class="{
                ghost: c.sold_out || c.claimed_this_hour,
                disabled: claimingId === c.id,
              }"
              @tap="onClaim(c)"
            >
              {{ claimLabel(c) }}
            </view>
          </view>
        </view>
      </scroll-view>
    </view>

    <view v-if="!isHot" class="search-wrap">
      <input
        v-model="keyword"
        class="search-input"
        confirm-type="search"
        placeholder="搜索参与折扣的商品"
        placeholder-class="ph"
        @confirm="searchProducts"
      />
      <view class="search-btn" @tap="searchProducts">搜索</view>
    </view>

    <view v-if="!isHot" class="prod-title">可用券商品推荐</view>
    <view v-if="!isHot" class="prod-grid">
      <view
        v-for="item in products"
        :key="item.id"
        class="prod-card"
        @tap="goDetail(item.id)"
      >
        <image
          v-if="item.cover_url"
          class="prod-img"
          :src="fileUrl(item.cover_url)"
          mode="aspectFill"
          lazy-load
        />
        <view v-else class="prod-img placeholder" />
        <text class="prod-name">{{ item.title }}</text>
        <text class="prod-tag">{{ couponHint }}</text>
        <view class="prod-bottom">
          <text class="prod-price">¥{{ item.price }}</text>
          <text class="prod-sold">热卖{{ item.sold }}+</text>
        </view>
      </view>
    </view>
    <view v-if="!isHot && !products.length" class="empty">暂无审核通过的活动商品</view>
  </view>
</template>

<script setup>
import { computed, onUnmounted, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api, fileUrl, getToken } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'

const statusBarHeight = ref(0)
const activityId = ref(0)
const detail = ref({})
const products = ref([])
const keyword = ref('')
const checking = ref(false)
const claimingId = ref(0)
const claimingNewcomer = ref(false)
const countdown = ref('00:00:00')
let timer = null

try {
  const info = uni.getSystemInfoSync()
  statusBarHeight.value = info.statusBarHeight || 0
} catch (e) {
  statusBarHeight.value = 0
}

const coverSrc = computed(() => {
  if (detail.value.cover_url) return fileUrl(detail.value.cover_url)
  if (detail.value.theme === 'newuser') return '/static/activity-newuser.png'
  if (detail.value.theme === 'hot') return '/static/activity-hot.png'
  return '/static/activity-signin.png'
})

const isNewuser = computed(() => detail.value.theme === 'newuser')
const isHot = computed(() => detail.value.theme === 'hot')
const isSignin = computed(() => detail.value.theme === 'signin')
const seckillSlots = computed(() => detail.value.seckill?.slots || [])
const countdownShort = computed(() => {
  const parts = String(countdown.value || '').split(':')
  if (parts.length < 3) return countdown.value || ''
  return `${parts[1]}:${parts[2]}`
})
const selectedSlot = ref('')
const seckillLoadedAt = ref(0)
const newcomer = computed(() => detail.value.newcomer || {})
const stages = computed(() => newcomer.value.stages || [])

const newcomerSub = computed(() => {
  if (newcomer.value.stopped) return '已停止发放后续券'
  if (!newcomer.value.claimed) return '领取第1张券后开始 24 小时计时'
  if (countdown.value && countdown.value !== '--') {
    return `本阶段剩余 ${countdown.value}`
  }
  if (newcomer.value.joined && Number(newcomer.value.paid_orders || 0) >= 2) {
    return '三张券已全部到账，请尽快使用'
  }
  return '第1单减5 · 第2单减10 · 满2单再减20'
})

const streakText = computed(() => {
  const n = detail.value.checked_today
    ? detail.value.consecutive || 0
    : Math.max(0, (detail.value.next_day || 1) - 1)
  return `${n}/7 天`
})

const streakPct = computed(() => {
  const n = detail.value.checked_today
    ? detail.value.consecutive || 0
    : Math.max(0, (detail.value.next_day || 1) - 1)
  return `${Math.min(100, (n / 7) * 100)}%`
})

const checkedCount = computed(() => {
  return (detail.value.days || []).filter((d) => d.status === 'done').length
})

const hourLabel = computed(() => {
  const hk = detail.value.hour_key || ''
  const part = hk.split('-').pop()
  return part ? `${part}:00` : '--'
})

const couponHint = computed(() => {
  if (isNewuser.value) {
    const s = stages.value.find((x) => x.status === 'active') || stages.value[0]
    if (s) return `无门槛减${Number(s.discount_amount)}`
    return '新人专享'
  }
  const c = (detail.value.coupons || [])[0]
  if (!c) return '活动专享'
  if (Number(c.min_amount) > 0) {
    return `满${Number(c.min_amount)}减${Number(c.discount_amount)}`
  }
  return `无门槛减${Number(c.discount_amount)}`
})

function dayLabel(d) {
  if (d.status === 'done') return `第${d.day}天`
  if (d.status === 'today') return '今日'
  if (d.status === 'tomorrow') return '明日领'
  return `第${d.day}天`
}

function minText(c) {
  if (Number(c.min_amount) > 0) return `满${Number(c.min_amount)}可用 · ${c.coin_cost}金币`
  return `无门槛 · ${c.coin_cost}金币`
}

function claimLabel(c) {
  if (c.sold_out) return '已抢完'
  if (c.claimed_this_hour) return '已抢到'
  if (claimingId.value === c.id) return '抢购中'
  return `${c.coin_cost}金币抢`
}

function goBack() {
  safeBack('/pages/index/index')
}

function showRules() {
  if (isHot.value) {
    uni.showModal({
      title: '限时秒杀规则',
      content:
        '1. 每天三场：上午 08:00、中午 12:00、晚上 20:00。\n2. 未开场可预约，开场前 30 分钟会在消息「提醒」中通知。\n3. 开场后才能以秒杀价购买，数量有限抢完即止。\n4. 当日结束后秒杀商品清空，次日需商家重新申报。',
      showCancel: false,
    })
    return
  }
  if (isNewuser.value) {
    uni.showModal({
      title: '新人活动规则',
      content:
        '1. 仅注册未满 30 天的用户可参加。\n2. 进入会场后需手动领取第 1 张无门槛 5 元券，领取后开始 24 小时计时。\n3. 支付成功第 1 单解锁 10 元券；支付成功第 2 单发放 20 元券。\n4. 每个阶段限 24 小时，超时未支付成功则停止发放后续券。\n5. 券仅可抵扣本活动审核通过、且该商品勾选了对应券的商品。',
      showCancel: false,
    })
    return
  }
  uni.showModal({
    title: '活动规则',
    content:
      '1. 每日可签到 1 次，连续 7 天金币递增。\n2. 金币可在每个整点兑换限量券，抢完即止，下一整点刷新库存。\n3. 每人每券每小时限抢 1 张。\n4. 券领取后 7 天内有效，可在提交订单时抵扣，也可从「我的券包」进入会场使用。',
    showCancel: false,
  })
}

function stageBtn(s) {
  if (s.status === 'need_login') return '去登录'
  if (s.status === 'ineligible') return '不可参加'
  if (s.status === 'claimable') return claimingNewcomer.value ? '领取中...' : '去领取'
  if (s.status === 'active') return '去下单 >'
  if (s.status === 'done') return '已领取'
  if (s.status === 'missed') return '已失效'
  return '待解锁'
}

function stageIcon(s) {
  if (s.status === 'done') return '✓'
  if (s.status === 'missed') return '×'
  if (s.status === 'claimable' || s.status === 'active') return '●'
  return '🔒'
}

function stageProgress(s) {
  if (s.status === 'done') return '已解锁'
  if (s.status === 'claimable') return '待领取'
  if (s.status === 'active') return '进行中'
  if (s.status === 'missed') return '已结束'
  return '待解锁'
}

async function claimStage1() {
  if (!ensureLogin() || claimingNewcomer.value) return
  claimingNewcomer.value = true
  try {
    await api.activityNewcomerClaim(activityId.value)
    uni.showToast({ title: '已领取，24小时内有效', icon: 'none' })
    await loadDetail()
  } catch (e) {
    // toast handled
  } finally {
    claimingNewcomer.value = false
  }
}

function onStageTap(s) {
  if (s.status === 'need_login') {
    uni.navigateTo({ url: '/pages/auth/login' })
    return
  }
  if (s.status === 'claimable') {
    claimStage1()
    return
  }
  if (s.status === 'active' || s.status === 'done') {
    uni.pageScrollTo({ selector: '.prod-title', duration: 280 })
  }
}

function ensureLogin() {
  if (getToken()) return true
  uni.navigateTo({ url: '/pages/auth/login' })
  return false
}

async function loadDetail() {
  if (!activityId.value) return
  try {
    const res = await api.activityDetail(activityId.value, {
      keyword: keyword.value || undefined,
    })
    detail.value = res.data || {}
    if (res.data?.theme === 'hot') {
      seckillLoadedAt.value = Date.now()
      const cur = res.data.seckill?.current?.key || res.data.seckill?.next?.key || 'morning'
      if (!selectedSlot.value) selectedSlot.value = cur
      await loadSeckillProducts()
    } else {
      products.value = res.data?.products || []
    }
    tickCountdown()
  } catch (e) {
    detail.value = {}
    products.value = []
  }
}

async function loadSeckillProducts() {
  if (!activityId.value) return
  try {
    const res = await api.activityProducts(activityId.value, {
      slot: selectedSlot.value || undefined,
    })
    products.value = res.data?.items || []
    if (res.data?.seckill) {
      detail.value = { ...detail.value, seckill: res.data.seckill }
      seckillLoadedAt.value = Date.now()
    }
  } catch (e) {
    products.value = []
  }
}

async function switchSlot(key) {
  selectedSlot.value = key
  await loadSeckillProducts()
}

function slotStateText(s) {
  if (s.status === 'live') return '疯抢中'
  if (s.status === 'ended') return '已结束'
  return '即将开始'
}

function seckillBtnText(item) {
  if (item.sale_status === 'ended' || item.remain_qty <= 0) return '已结束'
  if (item.sale_status === 'upcoming') return item.reminded ? '已预约' : '预约'
  return '抢'
}

function seckillBtnClass(item) {
  if (item.sale_status === 'ended' || item.remain_qty <= 0) return 'gone'
  if (item.sale_status === 'upcoming') return item.reminded ? 'reminded' : 'wait'
  return 'grab'
}

async function onSeckillTap(item) {
  if (item.sale_status === 'ended' || item.remain_qty <= 0) return
  if (item.sale_status === 'upcoming') {
    if (!ensureLogin() || item.reminded) return
    try {
      await api.activityRemind(activityId.value, { product_id: item.id, slot: selectedSlot.value })
      uni.showToast({ title: '已预约，开抢前会提醒', icon: 'none' })
      await loadSeckillProducts()
    } catch (e) {
      // handled
    }
    return
  }
  if (!ensureLogin()) return
  uni.navigateTo({
    url: `/pages/order/confirm?product_id=${item.id}&quantity=1&seckill=1&activity_id=${activityId.value}`,
  })
}

async function searchProducts() {
  if (!activityId.value) return
  try {
    const res = await api.activityProducts(activityId.value, {
      keyword: keyword.value || undefined,
    })
    products.value = res.data?.items || []
  } catch (e) {
    products.value = []
  }
}

function onHeroTap() {
  if (isSignin.value) onCheckin()
}

async function onCheckin() {
  if (!ensureLogin() || checking.value || detail.value.checked_today) return
  checking.value = true
  try {
    const res = await api.activityCheckin(activityId.value)
    uni.showToast({ title: `金币+${res.data?.gained || 0}`, icon: 'none' })
    await loadDetail()
  } catch (e) {
    // toast handled
  } finally {
    checking.value = false
  }
}

async function onClaim(c) {
  if (c.sold_out || c.claimed_this_hour) return
  if (!ensureLogin() || claimingId.value) return
  claimingId.value = c.id
  try {
    await api.activityClaim(activityId.value, c.id)
    uni.showToast({ title: '已放入券包', icon: 'success' })
    await loadDetail()
  } catch (e) {
    // toast handled
  } finally {
    claimingId.value = 0
  }
}

function goDetail(id) {
  uni.navigateTo({ url: `/pages/product/detail?id=${id}` })
}

function tickCountdown() {
  if (isHot.value) {
    const slots = detail.value.seckill?.slots || []
    const cur = slots.find((s) => s.key === selectedSlot.value) || detail.value.seckill?.current
    const sec0 = Number(cur?.remain_seconds || 0)
    const elapsed = seckillLoadedAt.value ? Math.floor((Date.now() - seckillLoadedAt.value) / 1000) : 0
    const sec = Math.max(0, sec0 - elapsed)
    if (!sec) {
      countdown.value = '00:00:00'
      return
    }
    const h = Math.floor(sec / 3600)
    const m = Math.floor((sec % 3600) / 60)
    const s = Math.floor(sec % 60)
    const pad = (n) => String(n).padStart(2, '0')
    countdown.value = `${pad(h)}:${pad(m)}:${pad(s)}`
    return
  }
  const raw = isNewuser.value
    ? newcomer.value.stage_ends_at
    : detail.value.next_refresh_at
  if (!raw) {
    countdown.value = '--'
    return
  }
  const end = new Date(raw).getTime()
  const left = Math.max(0, end - Date.now())
  const h = Math.floor(left / 3600000)
  const m = Math.floor((left % 3600000) / 60000)
  const s = Math.floor((left % 60000) / 1000)
  const pad = (n) => String(n).padStart(2, '0')
  countdown.value = `${pad(h)}:${pad(m)}:${pad(s)}`
}

onLoad((query) => {
  activityId.value = Number(query.id || 0)
})

onShow(() => {
  loadDetail()
  if (timer) clearInterval(timer)
  timer = setInterval(tickCountdown, 1000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 48rpx;
}
.hero {
  position: relative;
  padding-bottom: 24rpx;
}
.nav {
  position: relative;
  z-index: 5;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8rpx 20rpx 12rpx;
}
.nav-back {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: rgba(0, 0, 0, 0.25);
  color: #fff;
  text-align: center;
  line-height: 50rpx;
  font-size: 40rpx;
}
.nav-title {
  color: #fff;
  font-size: 32rpx;
  font-weight: 700;
}
.nav-rule {
  color: #fff;
  font-size: 24rpx;
  padding: 8rpx 16rpx;
  border: 1rpx solid rgba(255, 255, 255, 0.55);
  border-radius: 24rpx;
}
.hero-img {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  height: 360rpx;
  width: 100%;
  opacity: 1;
}
.hero-mask {
  position: absolute;
  left: 0;
  right: 0;
  top: 0;
  height: 360rpx;
  background: linear-gradient(180deg, rgba(196, 26, 22, 0.3), #c41a16);
}
.balance {
  position: relative;
  z-index: 2;
  padding: 24rpx 40rpx 8rpx;
  color: #fff;
}
.bal-label {
  font-size: 24rpx;
  opacity: 0.9;
}
.bal-row {
  display: flex;
  align-items: baseline;
  gap: 10rpx;
  margin-top: 8rpx;
}
.bal-num {
  font-size: 72rpx;
  font-weight: 800;
  line-height: 1;
}
.bal-unit {
  font-size: 26rpx;
}
.bal-hint {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
  color: #ffe9a8;
}
.bal-bar {
  margin-top: 16rpx;
  height: 8rpx;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 8rpx;
  overflow: hidden;
}
.bal-bar-in {
  height: 100%;
  background: #ffd76a;
}
.card {
  margin: 0 24rpx 20rpx;
  background: #fff;
  border-radius: 20rpx;
  padding: 24rpx;
}
.card-head {
  margin-bottom: 16rpx;
}
.card-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #222;
}
.card-sub {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: #999;
}
.day-scroll {
  width: 100%;
  white-space: nowrap;
}
.day-row {
  display: flex;
  gap: 16rpx;
}
.day-item {
  width: 120rpx;
  flex-shrink: 0;
  background: #f7f7f7;
  border-radius: 16rpx;
  padding: 16rpx 8rpx;
  text-align: center;
}
.day-item.done {
  background: #fff4e5;
}
.day-item.today {
  background: #ffe8e0;
  border: 1rpx solid #e1251b;
}
.day-coins {
  display: block;
  color: #c45c00;
  font-weight: 700;
  font-size: 26rpx;
}
.day-label {
  display: block;
  margin-top: 8rpx;
  font-size: 20rpx;
  color: #888;
}
.checkin-btn {
  margin-top: 24rpx;
  height: 88rpx;
  line-height: 88rpx;
  text-align: center;
  background: linear-gradient(90deg, #e1251b, #ff5a3d);
  color: #fff;
  border-radius: 44rpx;
  font-size: 32rpx;
  font-weight: 700;
}
.checkin-btn.disabled {
  background: #ccc;
}
.coupon-scroll {
  width: 100%;
}
.coupon-row {
  display: flex;
  gap: 16rpx;
}
.coupon-card {
  position: relative;
  width: 240rpx;
  flex-shrink: 0;
  background: linear-gradient(180deg, #fff5f0, #fff);
  border: 1rpx solid #ffd0c2;
  border-radius: 16rpx;
  padding: 20rpx 16rpx;
}
.coupon-card.sold {
  filter: grayscale(0.4);
}
.sold-mask {
  position: absolute;
  right: 8rpx;
  top: 8rpx;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 20rpx;
  padding: 4rpx 10rpx;
  border-radius: 8rpx;
}
.c-kind {
  font-size: 22rpx;
  color: #e1251b;
}
.c-off {
  display: block;
  margin-top: 6rpx;
  font-size: 44rpx;
  font-weight: 800;
  color: #e1251b;
}
.c-min,
.c-stock {
  display: block;
  font-size: 20rpx;
  color: #888;
  margin-top: 4rpx;
}
.c-btn {
  margin-top: 14rpx;
  height: 56rpx;
  line-height: 56rpx;
  text-align: center;
  background: #e1251b;
  color: #fff;
  border-radius: 28rpx;
  font-size: 22rpx;
}
.c-btn.ghost {
  background: #eee;
  color: #999;
}
.search-wrap {
  margin: 8rpx 24rpx 16rpx;
  display: flex;
  align-items: center;
  background: #fff;
  border: 2rpx solid #ff9a3d;
  border-radius: 40rpx;
  padding: 6rpx 6rpx 6rpx 24rpx;
}
.search-input {
  flex: 1;
  height: 64rpx;
  font-size: 26rpx;
}
.ph {
  color: #bbb;
}
.search-btn {
  background: #ff7a18;
  color: #fff;
  padding: 14rpx 28rpx;
  border-radius: 32rpx;
  font-size: 26rpx;
}
.prod-title {
  margin: 8rpx 28rpx 12rpx;
  font-size: 30rpx;
  font-weight: 700;
  color: #333;
}
.prod-grid {
  display: flex;
  flex-wrap: wrap;
  padding: 0 18rpx;
  gap: 12rpx;
}
.prod-card {
  width: calc(50% - 6rpx);
  background: #fff;
  border-radius: 16rpx;
  overflow: hidden;
  box-sizing: border-box;
  padding-bottom: 16rpx;
}
.prod-img {
  width: 100%;
  height: 280rpx;
}
.placeholder {
  background: #ececec;
}
.prod-name {
  display: block;
  margin: 12rpx 16rpx 0;
  font-size: 26rpx;
  color: #222;
  height: 72rpx;
  overflow: hidden;
}
.prod-tag {
  display: block;
  margin: 6rpx 16rpx 0;
  font-size: 20rpx;
  color: #e1251b;
}
.prod-bottom {
  margin: 8rpx 16rpx 0;
  display: flex;
  justify-content: space-between;
  align-items: baseline;
}
.prod-price {
  color: #e1251b;
  font-weight: 700;
  font-size: 30rpx;
}
.prod-sold {
  font-size: 20rpx;
  color: #999;
}
.empty {
  text-align: center;
  color: #999;
  padding: 40rpx;
}
.page.newuser {
  background: linear-gradient(180deg, #9ec4f5 0%, #eef4ff 420rpx, #f5f5f5 100%);
}
.page.newuser .hero-img {
  height: 420rpx;
  opacity: 1;
}
.page.newuser .hero-mask {
  height: 420rpx;
  background: linear-gradient(180deg, rgba(20, 50, 110, 0.28), rgba(238, 244, 255, 0.15));
}
.page.newuser .search-wrap {
  border-color: #2b6de8;
}
.page.newuser .search-btn {
  background: #2b6de8;
}
.hero-spacer {
  height: 280rpx;
}
.card.stages {
  margin-top: -36rpx;
  position: relative;
  z-index: 4;
  box-shadow: 0 12rpx 32rpx rgba(30, 80, 160, 0.12);
}
.card-head.row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
}
.ban {
  margin-bottom: 16rpx;
  padding: 12rpx 16rpx;
  background: #fff4e8;
  color: #c45c00;
  font-size: 22rpx;
  border-radius: 12rpx;
}
.stage-row {
  display: flex;
  gap: 12rpx;
}
.stage-col {
  flex: 1;
  border-radius: 16rpx;
  padding: 16rpx 8rpx 18rpx;
  text-align: center;
  background: linear-gradient(180deg, #f3f6ff, #fff);
  opacity: 0.55;
}
.stage-col.active,
.stage-col.claimable {
  opacity: 1;
  background: #fff;
  border: 2rpx solid #2b6de8;
  box-shadow: 0 8rpx 20rpx rgba(43, 109, 232, 0.16);
}
.stage-col.done {
  opacity: 1;
  background: #f3f8ff;
}
.stage-col.missed {
  opacity: 0.7;
  filter: grayscale(0.4);
}
.s-tag {
  display: block;
  font-size: 20rpx;
  color: #2b6de8;
}
.s-off {
  display: block;
  margin-top: 8rpx;
  font-size: 44rpx;
  font-weight: 800;
  color: #1a4fb8;
  line-height: 1.1;
}
.s-min {
  display: block;
  margin-top: 4rpx;
  font-size: 20rpx;
  color: #888;
}
.s-btn {
  margin-top: 14rpx;
  height: 52rpx;
  line-height: 52rpx;
  border-radius: 26rpx;
  font-size: 22rpx;
  color: #999;
  border: 1rpx solid #ddd;
}
.stage-col.active .s-btn,
.stage-col.claimable .s-btn {
  background: #2b6de8;
  color: #fff;
  border: none;
  font-weight: 700;
}
.stage-col.done .s-btn {
  background: #e8f0ff;
  color: #2b6de8;
  border: none;
}
.stage-progress {
  margin-top: 20rpx;
  display: flex;
  justify-content: space-between;
  padding-top: 16rpx;
  border-top: 1rpx dashed #e6e6e6;
}
.p-item {
  flex: 1;
  text-align: center;
}
.p-icon {
  display: block;
  font-size: 24rpx;
  color: #2b6de8;
}
.p-text {
  display: block;
  margin-top: 4rpx;
  font-size: 20rpx;
  color: #888;
}
.page.signin {
  background: #f5f5f5;
}
.page.signin .hero {
  background: #d41e18;
  padding-bottom: 0;
}
.page.signin .hero-img {
  position: relative;
  top: auto;
  height: auto;
  opacity: 1;
}
.signin-spacer {
  display: none;
}
.coin-strip {
  margin: -36rpx 24rpx 20rpx;
  position: relative;
  z-index: 4;
  background: #fff;
  border-radius: 20rpx;
  padding: 24rpx 28rpx;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24rpx;
  box-shadow: 0 8rpx 24rpx rgba(212, 30, 24, 0.12);
}
.coin-strip .bal-bar {
  margin-top: 0;
  background: #f3e6e4;
}
.coin-strip .bal-bar-in {
  background: #e1251b;
}
.coin-label {
  display: block;
  font-size: 22rpx;
  color: #999;
}
.coin-row {
  display: flex;
  align-items: baseline;
  gap: 8rpx;
  margin-top: 4rpx;
}
.coin-num {
  font-size: 52rpx;
  font-weight: 800;
  color: #e1251b;
  line-height: 1;
}
.coin-unit {
  font-size: 22rpx;
  color: #e1251b;
}
.coin-right {
  flex: 1;
  min-width: 0;
}
.coin-hint {
  display: block;
  font-size: 26rpx;
  font-weight: 600;
  color: #333;
}
.coin-sub {
  display: block;
  margin-top: 4rpx;
  margin-bottom: 12rpx;
  font-size: 20rpx;
  color: #999;
}
.page.signin .card.checkin {
  margin-top: 0;
}
.page.hot {
  background: #f5f5f5;
}
.page.hot .hero-img {
  height: 420rpx;
  opacity: 1;
}
.hot-spacer {
  height: 360rpx;
}
.seckill-board {
  margin-top: -48rpx;
  position: relative;
  z-index: 4;
}
.slot-bar {
  display: flex;
  background: #fff;
  margin: 0 20rpx;
  border-radius: 16rpx;
  overflow: hidden;
}
.slot-item {
  flex: 1;
  padding: 20rpx 8rpx;
  text-align: center;
  background: #fff4f2;
}
.slot-item.on {
  background: #fff;
}
.slot-time {
  display: block;
  font-size: 30rpx;
  font-weight: 800;
  color: #333;
}
.slot-item.live .slot-time,
.slot-item.on .slot-time {
  color: #e1251b;
}
.slot-state {
  display: block;
  margin-top: 4rpx;
  font-size: 20rpx;
  color: #999;
}
.slot-item.live .slot-state {
  color: #e1251b;
  font-weight: 700;
}
.slot-cd {
  display: block;
  font-size: 20rpx;
  color: #e1251b;
}
.sk-list {
  padding: 16rpx 20rpx 40rpx;
}
.sk-card {
  display: flex;
  background: #fff;
  border-radius: 16rpx;
  padding: 20rpx;
  margin-bottom: 16rpx;
}
.sk-img {
  position: relative;
  width: 220rpx;
  height: 220rpx;
  border-radius: 12rpx;
  overflow: hidden;
  flex-shrink: 0;
  background: #f3f3f3;
}
.sk-cover,
.sk-ph {
  width: 100%;
  height: 100%;
}
.sk-badge {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 0;
  height: 36rpx;
  line-height: 36rpx;
  text-align: center;
  background: rgba(0, 0, 0, 0.55);
  color: #fff;
  font-size: 18rpx;
}
.sk-info {
  flex: 1;
  margin-left: 16rpx;
  min-width: 0;
}
.sk-tags {
  display: flex;
  gap: 8rpx;
  margin-bottom: 6rpx;
}
.sk-tag {
  font-size: 18rpx;
  color: #e1251b;
  background: #fff1f0;
  padding: 2rpx 8rpx;
  border-radius: 6rpx;
}
.sk-tag.sub {
  color: #c41a16;
  background: #fff7e6;
}
.sk-title {
  display: block;
  font-size: 28rpx;
  color: #222;
  font-weight: 600;
  line-height: 1.4;
  height: 76rpx;
  overflow: hidden;
}
.sk-stock {
  display: block;
  margin-top: 6rpx;
  font-size: 22rpx;
  color: #999;
}
.sk-bar {
  margin-top: 8rpx;
  height: 8rpx;
  background: #ffe4e1;
  border-radius: 4rpx;
  overflow: hidden;
}
.sk-bar-in {
  height: 100%;
  background: #e1251b;
}
.sk-price-row {
  margin-top: 10rpx;
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
}
.sk-off {
  display: block;
  font-size: 20rpx;
  color: #e1251b;
}
.sk-pay {
  display: flex;
  align-items: baseline;
}
.sk-yen {
  font-size: 22rpx;
  color: #e1251b;
  font-weight: 700;
}
.sk-num {
  font-size: 40rpx;
  color: #e1251b;
  font-weight: 800;
}
.sk-origin {
  margin-left: 8rpx;
  font-size: 22rpx;
  color: #bbb;
  text-decoration: line-through;
}
.sk-btn {
  width: 96rpx;
  height: 96rpx;
  border-radius: 50%;
  text-align: center;
  line-height: 96rpx;
  color: #fff;
  font-size: 32rpx;
  font-weight: 800;
  background: linear-gradient(180deg, #ff6034, #ee0a24);
}
.sk-btn.wait,
.sk-btn.reminded {
  width: auto;
  height: 64rpx;
  line-height: 64rpx;
  border-radius: 32rpx;
  padding: 0 22rpx;
  font-size: 24rpx;
  background: #fff;
  color: #e1251b;
  border: 2rpx solid #e1251b;
}
.sk-btn.reminded {
  color: #999;
  border-color: #ddd;
}
.sk-btn.gone {
  background: #ccc;
}
</style>
