<template>
  <view class="page">
    <template v-if="product">
      <view class="nav" :style="{ paddingTop: statusBarHeight + 'px' }">
        <view class="nav-inner">
          <view class="nav-back" @tap="goBack">‹</view>
          <text class="nav-title">商品详情</text>
        </view>
      </view>

      <view class="body" :style="{ paddingTop: navHeight + 'px' }">
        <image
          v-if="product.cover_url"
          class="cover"
          :src="fileUrl(product.cover_url)"
          mode="aspectFit"
        />
        <view v-else class="cover placeholder">
          <text class="ph">暂无更多内容</text>
        </view>

        <view class="price-card">
          <view class="price-main">
            <view class="price-num">
              <text class="p-sym">¥</text>
              <text class="p-int">{{ splitPrice(product.price).int }}</text>
              <text class="p-dec">{{ splitPrice(product.price).dec }}</text>
            </view>
            <text v-if="product.original_price" class="origin">¥{{ product.original_price }}</text>
            <view class="price-tags">
              <text class="sv-tag">极速退款</text>
              <text class="sv-tag">价保30天</text>
            </view>
          </view>
          <text class="price-sold">已售{{ product.sold || 0 }}件</text>
        </view>

        <view class="card">
          <text class="title">{{ product.title }}</text>
          <text class="desc">{{ product.desc || '暂无更多内容' }}</text>
          <view class="services">
            <text class="sv">✓ 七天无理由退换</text>
            <text class="sv">✓ 包邮</text>
            <text class="sv">✓ 假一赔十</text>
          </view>
          <text v-if="product.province" class="ship">发货地：{{ product.province }}</text>
          <view class="shop-row" @tap="goShop">
            <view class="shop-left">
              <text class="shop">店铺：{{ product.shop_name || '暂无更多内容' }}</text>
              <text v-if="isSelf" class="shop-self">自营</text>
            </view>
            <view class="shop-enter">进店逛逛 ›</view>
          </view>
        </view>

        <view class="card">
          <view class="review-head">
            <text class="block-title">商品评价（{{ reviewCounts.all || 0 }}）</text>
          </view>
          <view class="tabs">
            <text
              v-for="t in reviewTabs"
              :key="t.key"
              class="tab"
              :class="{ on: reviewLevel === t.key }"
              @tap="switchLevel(t.key)"
            >{{ t.label }}({{ reviewCounts[t.key] || 0 }})</text>
          </view>

          <view v-for="r in visibleReviews" :key="r.id" class="review-item">
            <view class="review-top">
              <view
                v-if="!r.is_anonymous"
                class="avatar"
                :style="avatarStyle(r.avatar)"
              >
                <text class="avatar-letter">{{ avatarLetter({ nickname: r.nickname }) }}</text>
              </view>
              <view v-else class="avatar anon">
                <text class="avatar-letter">匿</text>
              </view>
              <text class="nick">{{ r.is_anonymous ? '匿名用户' : (r.nickname || '用户') }}</text>
              <text class="level-tag" :class="r.level">{{ levelText(r.level) }}</text>
            </view>
            <text class="review-content">{{ r.content || '此用户未填写文字评价' }}</text>
            <text class="review-scores">
              整体{{ r.score_overall }} · 物流{{ r.score_logistics }} · 售后{{ r.score_aftersale }} · 咨询{{ r.score_consult }}
            </text>
            <view v-if="r.append" class="append-box">
              <text class="append-label">追评</text>
              <text class="append-text">{{ r.append.content }}</text>
              <view v-if="r.append.images && r.append.images.length" class="append-imgs">
                <image
                  v-for="img in r.append.images"
                  :key="img"
                  class="append-img"
                  :src="fileUrl(img)"
                  mode="aspectFill"
                />
              </view>
            </view>
            <view class="review-ops">
              <text class="op" :class="{ on: r.liked }" @tap="toggleLike(r)">
                {{ r.liked ? '已赞' : '点赞' }} {{ r.like_count || 0 }}
              </text>
              <text class="op" @tap="toggleComments(r)">评论 {{ (r.comments || []).length }}</text>
            </view>
            <view v-if="commentOpen[r.id]" class="cmt-box">
              <view
                v-for="c in r.comments || []"
                :key="c.id"
                class="cmt"
                @tap="setReply(r, c)"
              >
                <text class="cmt-name">{{ c.nickname }}</text>
                <text v-if="c.reply_to" class="cmt-to">回复 {{ c.reply_to }}</text>
                <text class="cmt-text">{{ c.content }}</text>
              </view>
              <view v-if="!(r.comments || []).length" class="cmt-empty">还没有评论，来说两句</view>
              <view class="cmt-input-row">
                <input
                  class="cmt-input"
                  :value="commentDraft[r.id] || ''"
                  :placeholder="replyTo[r.id] ? ('回复 ' + replyTo[r.id].nickname) : '写评论...'"
                  placeholder-class="ph"
                  confirm-type="send"
                  @input="onDraft(r, $event)"
                  @confirm="sendComment(r)"
                />
                <text class="cmt-send" @tap="sendComment(r)">发送</text>
              </view>
            </view>
          </view>

          <view
            v-if="!reviewsExpanded && stackedCount > 0"
            class="stack-wrap"
            @tap="reviewsExpanded = true"
          >
            <view class="stack-card s3" />
            <view class="stack-card s2" />
            <view class="stack-card s1">
              <text class="stack-text">还有 {{ stackedCount }} 条评价，点击展开</text>
            </view>
          </view>

          <view
            v-if="reviewsExpanded && stackedCount > 0"
            class="collapse"
            @tap="reviewsExpanded = false"
          >收起评价</view>

          <view v-if="!reviews.length" class="ph-block">暂无评价</view>
        </view>

        <view class="card">
          <view class="review-head">
            <text class="block-title">店铺其他商品</text>
            <text class="shop-link" @tap="goShop">进店逛逛 ›</text>
          </view>
          <view
            v-for="p in others"
            :key="p.id"
            class="other"
            @tap="reload(p.id)"
          >
            <image
              v-if="p.cover_url"
              class="other-img"
              :src="fileUrl(p.cover_url)"
              mode="aspectFill"
              lazy-load
            />
            <view v-else class="other-img placeholder"></view>
            <view class="other-info">
              <text class="other-title">{{ p.title }}</text>
              <text class="other-price">¥{{ p.price }}</text>
            </view>
          </view>
          <view v-if="!others.length" class="ph-block">暂无更多内容</view>
        </view>
      </view>

      <view class="bottom">
        <view class="side" @tap="goShop">
          <text class="side-t">店铺</text>
        </view>
        <view class="side" @tap="goCs">
          <text class="side-t">客服</text>
        </view>
        <view class="btn ghost" @tap="addCart">加入购物车</view>
        <view class="btn" @tap="buyNow">立即购买</view>
      </view>
    </template>
    <view v-else class="empty">
      <text>商品不存在</text>
      <view class="empty-btn" @tap="goBack">返回</view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { api, fileUrl, getToken } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'
import { avatarStyle, avatarLetter } from '../../utils/user.js'

const statusBarHeight = ref(20)
const navHeight = ref(88)
const product = ref(null)
const others = ref([])
const reviews = ref([])
const reviewCounts = ref({ all: 0, good: 0, mid: 0, bad: 0 })
const reviewLevel = ref('all')
const reviewsExpanded = ref(false)
const commentOpen = ref({})
const commentDraft = ref({})
const replyTo = ref({})
let productId = 0

const reviewTabs = [
  { key: 'all', label: '全部' },
  { key: 'good', label: '好评' },
  { key: 'mid', label: '中评' },
  { key: 'bad', label: '差评' },
]

const visibleReviews = computed(() =>
  reviewsExpanded.value ? reviews.value : reviews.value.slice(0, 2)
)
const stackedCount = computed(() => Math.max(reviews.value.length - 2, 0))

function levelText(l) {
  return { good: '好评', mid: '中评', bad: '差评' }[l] || l
}

function splitPrice(p) {
  const s = String(p || '0')
  const dot = s.indexOf('.')
  if (dot < 0) return { int: s, dec: '' }
  return { int: s.slice(0, dot), dec: s.slice(dot) }
}

const isSelf = computed(() =>
  (product.value?.shop_name || '').includes('京东自营')
)

function goBack() {
  safeBack()
}

function ensureLogin() {
  if (getToken()) return true
  uni.navigateTo({ url: '/pages/auth/login' })
  return false
}

function goShop() {
  if (!product.value?.merchant_id) return
  uni.navigateTo({ url: `/pages/merchant/shop?id=${product.value.merchant_id}` })
}

function goCs() {
  if (!ensureLogin()) return
  if (!product.value?.merchant_id) return
  uni.navigateTo({ url: `/pages/msg/chat?merchant_id=${product.value.merchant_id}` })
}

function toggleComments(r) {
  commentOpen.value = { ...commentOpen.value, [r.id]: !commentOpen.value[r.id] }
}

function onDraft(r, e) {
  commentDraft.value = { ...commentDraft.value, [r.id]: e.detail.value }
}

function setReply(r, c) {
  replyTo.value = { ...replyTo.value, [r.id]: c }
}

async function toggleLike(r) {
  if (!ensureLogin()) return
  try {
    const res = await api.reviewLike(productId, r.id)
    r.liked = res.data.liked
    r.like_count = res.data.like_count
  } catch (e) {
    // handled
  }
}

async function sendComment(r) {
  if (!ensureLogin()) return
  const text = (commentDraft.value[r.id] || '').trim()
  if (!text) {
    uni.showToast({ title: '请输入评论', icon: 'none' })
    return
  }
  try {
    const parent = replyTo.value[r.id]
    const res = await api.reviewComment(productId, r.id, {
      content: text,
      parent_id: parent?.id,
    })
    const idx = reviews.value.findIndex((x) => x.id === r.id)
    if (idx >= 0) reviews.value[idx] = res.data
    commentDraft.value = { ...commentDraft.value, [r.id]: '' }
    replyTo.value = { ...replyTo.value, [r.id]: null }
    commentOpen.value = { ...commentOpen.value, [r.id]: true }
  } catch (e) {
    // handled
  }
}

async function loadReviews() {
  const params = { page: 1, page_size: 20 }
  if (reviewLevel.value !== 'all') params.level = reviewLevel.value
  const res = await api.productReviews(productId, params)
  reviews.value = res.data.items || []
  reviewCounts.value = res.data.counts || reviewCounts.value
}

async function load(id) {
  productId = id
  const res = await api.productDetail(id)
  product.value = res.data
  const mid = res.data.merchant_id
  if (mid) {
    const list = await api.products({ page: 1, page_size: 6, merchant_id: mid })
    others.value = (list.data?.items || []).filter((p) => p.id !== id).slice(0, 4)
  } else {
    others.value = []
  }
  await loadReviews()
}

function switchLevel(key) {
  reviewLevel.value = key
  reviewsExpanded.value = false
  loadReviews()
}

function reload(id) {
  // 用 navigateTo 保留当前详情页，返回时可回到上一件商品
  uni.navigateTo({ url: `/pages/product/detail?id=${id}` })
}

async function addCart() {
  if (!ensureLogin()) return
  await api.cartAdd({ product_id: productId, quantity: 1 })
  uni.showToast({ title: '已加入购物车', icon: 'success' })
}

function buyNow() {
  if (!ensureLogin()) return
  uni.navigateTo({
    url: `/pages/order/confirm?product_id=${productId}&quantity=1`,
  })
}

onLoad((q) => {
  load(Number(q.id))
})

onShow(() => {
  if (productId) {
    loadReviews()
  }
})

onMounted(() => {
  const info = uni.getSystemInfoSync()
  statusBarHeight.value = info.statusBarHeight || 20
  nextTick(() => {
    uni.createSelectorQuery()
      .select('.nav')
      .boundingClientRect((rect) => {
        if (rect?.height) navHeight.value = rect.height
      })
      .exec()
  })
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
  padding-bottom: 140rpx;
}
.nav {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  background: #fff;
  z-index: 20;
}
.nav-inner {
  display: flex;
  align-items: center;
  padding: 12rpx 20rpx;
  gap: 12rpx;
}
.nav-back {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  background: #f0f0f0;
  text-align: center;
  line-height: 52rpx;
  font-size: 40rpx;
  position: relative;
  z-index: 21;
}
.nav-title {
  font-size: 30rpx;
  font-weight: 600;
}
.cover {
  width: 100%; /* image 组件默认 320px 宽，必须显式撑满屏宽 */
  height: 560rpx;
  display: block; /* 覆盖 image 行内默认，消除底部基线缝隙 */
  background: #fff; /* aspectFit 完整显示时的留白底色 */
}
.cover.placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  background: #ececec;
}
.placeholder {
  background: #ececec;
}
.ph {
  color: #bbb;
}
.card {
  background: #fff;
  margin: 16rpx;
  border-radius: 12rpx;
  padding: 24rpx;
}
.price-card {
  margin: 16rpx;
  border-radius: 12rpx;
  padding: 24rpx;
  background: linear-gradient(135deg, #e1251b 0%, #ff6034 100%);
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.price-main {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 12rpx;
}
.price-num {
  display: flex;
  align-items: baseline;
  color: #fff;
}
.p-sym {
  font-size: 26rpx;
  font-weight: 700;
}
.p-int {
  font-size: 48rpx;
  font-weight: 700;
  letter-spacing: 1rpx;
}
.p-dec {
  font-size: 26rpx;
  font-weight: 700;
}
.price-card .origin {
  color: rgba(255, 255, 255, 0.8);
  text-decoration: line-through;
  font-size: 24rpx;
}
.price-tags {
  display: flex;
  gap: 8rpx;
}
.sv-tag {
  font-size: 20rpx;
  color: #fff;
  border: 1rpx solid rgba(255, 255, 255, 0.7);
  border-radius: 6rpx;
  padding: 2rpx 10rpx;
}
.price-sold {
  color: rgba(255, 255, 255, 0.92);
  font-size: 22rpx;
}
.title {
  display: block;
  margin-top: 4rpx;
  font-size: 30rpx;
  font-weight: 600;
  line-height: 1.4;
}
.desc {
  display: block;
  margin-top: 8rpx;
  color: #999;
  font-size: 24rpx;
}
.services {
  display: flex;
  flex-wrap: wrap;
  gap: 8rpx 20rpx;
  margin-top: 16rpx;
}
.sv {
  font-size: 22rpx;
  color: #e1251b;
  background: #fff5f4;
  padding: 6rpx 14rpx;
  border-radius: 6rpx;
}
.ship {
  display: block;
  margin-top: 16rpx;
  color: #666;
  font-size: 24rpx;
}
.shop-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16rpx;
  padding-top: 16rpx;
  border-top: 1rpx solid #f5f5f5;
}
.shop-left {
  display: flex;
  align-items: center;
  gap: 10rpx;
  min-width: 0;
}
.shop {
  color: #666;
  font-size: 26rpx;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.shop-self {
  flex-shrink: 0;
  background: #e1251b;
  color: #fff;
  font-size: 20rpx;
  padding: 2rpx 10rpx;
  border-radius: 6rpx;
}
.shop-enter {
  flex-shrink: 0;
  color: #e1251b;
  font-size: 24rpx;
  border: 1rpx solid #e1251b;
  border-radius: 26rpx;
  padding: 8rpx 20rpx;
}
.block-title {
  font-size: 28rpx;
  font-weight: 700;
  display: block;
}
.review-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12rpx;
}
.write-btn {
  color: #e1251b;
  font-size: 26rpx;
}
.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
  margin-bottom: 16rpx;
}
.tab {
  font-size: 22rpx;
  color: #666;
  background: #f5f5f5;
  padding: 8rpx 16rpx;
  border-radius: 20rpx;
}
.tab.on {
  color: #e1251b;
  background: #fff5f4;
}
.review-item {
  padding: 16rpx 0;
  border-bottom: 1rpx solid #f5f5f5;
}
.review-top {
  display: flex;
  align-items: center;
  gap: 12rpx;
}
.avatar {
  width: 56rpx;
  height: 56rpx;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.avatar.anon {
  background: #ccc;
}
.avatar-letter {
  color: #fff;
  font-size: 24rpx;
  font-weight: 700;
}
.nick {
  font-size: 26rpx;
  color: #333;
  font-weight: 600;
}
.stack-wrap {
  position: relative;
  height: 100rpx;
  margin-top: 12rpx;
  margin-bottom: 8rpx;
}
.stack-card {
  position: absolute;
  left: 0;
  right: 0;
  height: 72rpx;
  border-radius: 12rpx;
  background: #f7f7f7;
  border: 1rpx solid #eee;
}
.stack-card.s3 {
  top: 0;
  transform: scale(0.94);
  opacity: 0.5;
}
.stack-card.s2 {
  top: 10rpx;
  transform: scale(0.97);
  opacity: 0.75;
}
.stack-card.s1 {
  top: 22rpx;
  background: #fff5f4;
  border-color: #ffd4d0;
  display: flex;
  align-items: center;
  justify-content: center;
}
.stack-text {
  font-size: 24rpx;
  color: #e1251b;
}
.collapse {
  text-align: center;
  color: #999;
  font-size: 24rpx;
  padding: 16rpx 0 4rpx;
}
.level-tag {
  font-size: 20rpx;
  padding: 2rpx 10rpx;
  border-radius: 6rpx;
}
.level-tag.good {
  color: #e1251b;
  background: #fff5f4;
}
.level-tag.mid {
  color: #c45c00;
  background: #fff8f0;
}
.level-tag.bad {
  color: #666;
  background: #f0f0f0;
}
.review-content {
  display: block;
  margin-top: 10rpx;
  font-size: 26rpx;
  color: #333;
  line-height: 1.5;
}
.review-scores {
  display: block;
  margin-top: 8rpx;
  font-size: 22rpx;
  color: #999;
}
.append-box {
  margin-top: 12rpx;
  padding: 12rpx;
  background: #fafafa;
  border-radius: 8rpx;
}
.append-label {
  font-size: 22rpx;
  color: #e1251b;
  font-weight: 600;
  margin-right: 8rpx;
}
.append-text {
  font-size: 24rpx;
  color: #444;
  line-height: 1.5;
}
.append-imgs {
  display: flex;
  flex-wrap: wrap;
  gap: 8rpx;
  margin-top: 10rpx;
}
.append-img {
  width: 120rpx;
  height: 120rpx;
  border-radius: 8rpx;
  background: #eee;
}
.review-ops {
  display: flex;
  gap: 32rpx;
  margin-top: 12rpx;
}
.op {
  font-size: 24rpx;
  color: #888;
}
.op.on {
  color: #e1251b;
}
.cmt-box {
  margin-top: 12rpx;
  background: #f7f7f7;
  border-radius: 8rpx;
  padding: 12rpx;
}
.cmt {
  font-size: 24rpx;
  color: #444;
  line-height: 1.5;
  padding: 6rpx 0;
}
.cmt-name {
  color: #2d8cf0;
  margin-right: 8rpx;
}
.cmt-to {
  color: #999;
  margin-right: 8rpx;
}
.cmt-empty {
  font-size: 22rpx;
  color: #bbb;
  padding: 8rpx 0;
}
.cmt-input-row {
  display: flex;
  align-items: center;
  gap: 12rpx;
  margin-top: 8rpx;
}
.cmt-input {
  flex: 1;
  height: 56rpx;
  background: #fff;
  border-radius: 28rpx;
  padding: 0 16rpx;
  font-size: 24rpx;
}
.cmt-send {
  font-size: 24rpx;
  color: #e1251b;
}
.ph {
  color: #bbb;
}
.hint {
  margin-top: 12rpx;
  font-size: 22rpx;
  color: #bbb;
}
.ph-block {
  background: #f8f8f8;
  color: #bbb;
  text-align: center;
  padding: 48rpx 0;
  border-radius: 8rpx;
  margin-bottom: 12rpx;
}
.other {
  display: flex;
  gap: 12rpx;
  padding: 12rpx 0;
  border-bottom: 1rpx solid #f0f0f0;
}
.other-img {
  width: 100rpx;
  height: 100rpx;
  border-radius: 8rpx;
}
.other-title {
  font-size: 24rpx;
  color: #333;
}
.other-price {
  display: block;
  color: #e1251b;
  margin-top: 8rpx;
}
.bottom {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  gap: 12rpx;
  align-items: center;
  background: #fff;
  padding: 16rpx 20rpx;
  padding-bottom: calc(16rpx + env(safe-area-inset-bottom));
}
.side {
  width: 80rpx;
  text-align: center;
  flex-shrink: 0;
}
.side-t {
  font-size: 22rpx;
  color: #666;
}
.btn {
  flex: 1;
  text-align: center;
  background: #e1251b;
  color: #fff;
  padding: 20rpx;
  border-radius: 40rpx;
}
.btn.ghost {
  background: #ff9500;
}
.empty {
  text-align: center;
  padding: 200rpx 0;
  color: #999;
}
.empty-btn {
  display: inline-block;
  margin-top: 32rpx;
  padding: 14rpx 40rpx;
  border-radius: 32rpx;
  background: #e1251b;
  color: #fff;
  font-size: 28rpx;
}
</style>
