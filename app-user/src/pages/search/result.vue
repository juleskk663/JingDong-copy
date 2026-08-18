<template>
  <view class="page">
    <view class="header">
      <view class="nav">
        <view class="back" @tap="goBack">‹</view>
        <view class="search-bar" @tap="goSearchEntry">
          <text class="kw">{{ keyword || (searchType === 'merchant' ? '搜索店铺' : '搜索商品') }}</text>
        </view>
        <view class="search-btn" @tap="goSearchEntry">搜索</view>
      </view>
      <view class="type-bar">
        <view class="type-tabs">
          <view
            class="type-tab"
            :class="{ active: searchType === 'product' }"
            @tap="switchType('product')"
          >商品</view>
          <view
            class="type-tab"
            :class="{ active: searchType === 'merchant' }"
            @tap="switchType('merchant')"
          >店铺</view>
        </view>
      </view>
      <view v-if="searchType === 'product'" class="sort-bar">
        <view class="sort-btn" @tap="cycleSort">
          <text>{{ sortLabel }}</text>
          <text class="arrow">⇅</text>
        </view>
        <view class="filter-btn" :class="{ on: filterOn }" @tap="openFilter">筛选</view>
      </view>
    </view>

    <view class="list">
      <view
        v-if="searchType === 'product'"
        v-for="item in products"
        :key="item.id"
        class="product-item"
        @tap="goDetail(item.id)"
      >
        <image
          v-if="item.cover_url"
          class="product-img"
          :src="fileUrl(item.cover_url)"
          mode="aspectFill"
          lazy-load
        />
        <view v-else class="product-img placeholder"></view>
        <view class="product-info">
          <text class="product-title">{{ item.title }}</text>
          <text v-if="item.desc" class="product-desc">{{ item.desc }}</text>
          <text v-if="item.province" class="product-desc">发货地：{{ item.province }}</text>
          <view class="product-bottom">
            <text class="product-price">¥{{ item.price }}</text>
            <text class="sold">已售 {{ item.sold || 0 }}</text>
          </view>
        </view>
      </view>
      <view
        v-if="searchType === 'merchant'"
        v-for="shop in merchants"
        :key="'m-' + shop.id"
        class="merchant-item"
        @tap="goMerchant(shop.id)"
      >
        <view class="merchant-avatar">{{ String(shop.shop_name || '?').charAt(0) }}</view>
        <view class="merchant-body">
          <text class="merchant-name">{{ shop.shop_name }}</text>
          <text class="merchant-meta">
            {{ shop.is_new_shop ? '新店' : `评价 ${shop.review_count || 0}` }} · 在售 {{ shop.product_count || 0 }}
          </text>
        </view>
        <view class="merchant-enter">进店</view>
      </view>
      <view v-if="!loading && searchType === 'product' && !products.length" class="empty">没有找到相关商品</view>
      <view v-if="!loading && searchType === 'merchant' && !merchants.length" class="empty">没有找到相关店铺</view>
    </view>

    <view v-if="searchType === 'product' && filterVisible" class="mask" @tap="filterVisible = false">
      <view class="panel" @tap.stop>
        <text class="panel-title">价格区间</text>
        <view class="price-row">
          <input
            v-model="draftMin"
            class="price-input"
            type="digit"
            placeholder="最低价"
            placeholder-class="ph"
          />
          <text class="dash">—</text>
          <input
            v-model="draftMax"
            class="price-input"
            type="digit"
            placeholder="最高价"
            placeholder-class="ph"
          />
        </view>
        <text class="panel-title sub">发货地</text>
        <view class="provinces">
          <view
            v-for="p in PROVINCES"
            :key="p"
            class="chip"
            :class="{ active: draftProvince === p }"
            @tap="draftProvince = p"
          >{{ p }}</view>
        </view>
        <view class="panel-ops">
          <view class="ghost" @tap="resetFilter">重置</view>
          <view class="ok" @tap="applyFilter">确定</view>
        </view>
      </view>
    </view>
  </view>
</template>

<script setup>
import { ref, computed } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { api, fileUrl, getToken } from '../../utils/request.js'
import { safeBack } from '../../utils/nav.js'
import { addSearchHistory } from '../../utils/search.js'

const SORTS = [
  { value: 'default', label: '综合推荐' },
  { value: 'sold', label: '销量优先' },
  { value: 'review', label: '评价优先' },
]

const PROVINCES = [
  '全国',
  '北京', '上海', '广东', '浙江', '江苏', '山东', '四川', '湖北', '湖南',
  '河南', '河北', '福建', '安徽', '辽宁', '陕西', '重庆', '天津', '江西',
  '云南', '广西', '山西', '黑龙江', '吉林', '贵州', '海南', '甘肃', '内蒙古',
  '新疆', '宁夏', '青海', '西藏',
]

const keyword = ref('')
const searchType = ref('product')
const sort = ref('default')
const products = ref([])
const merchants = ref([])
const loading = ref(false)
const filterVisible = ref(false)
const priceMin = ref('')
const priceMax = ref('')
const province = ref('全国')
const draftMin = ref('')
const draftMax = ref('')
const draftProvince = ref('全国')

const sortLabel = computed(() => SORTS.find((s) => s.value === sort.value)?.label || '综合推荐')
const filterOn = computed(
  () => !!(priceMin.value || priceMax.value || (province.value && province.value !== '全国'))
)

function goBack() {
  safeBack('/pages/search/index')
}

function goSearchEntry() {
  uni.navigateBack({
    fail: () => uni.redirectTo({ url: '/pages/search/index' }),
  })
}

function goDetail(id) {
  uni.navigateTo({ url: `/pages/product/detail?id=${id}` })
}

function goMerchant(id) {
  uni.navigateTo({ url: `/pages/merchant/shop?id=${id}` })
}

function switchType(nextType) {
  if (searchType.value === nextType) return
  searchType.value = nextType
  load()
}

function cycleSort() {
  const i = SORTS.findIndex((s) => s.value === sort.value)
  sort.value = SORTS[(i + 1) % SORTS.length].value
  load()
}

function openFilter() {
  draftMin.value = priceMin.value
  draftMax.value = priceMax.value
  draftProvince.value = province.value || '全国'
  filterVisible.value = true
}

function resetFilter() {
  draftMin.value = ''
  draftMax.value = ''
  draftProvince.value = '全国'
}

function applyFilter() {
  let min = String(draftMin.value || '').trim()
  let max = String(draftMax.value || '').trim()
  if (min && Number.isNaN(Number(min))) {
    uni.showToast({ title: '请输入有效最低价', icon: 'none' })
    return
  }
  if (max && Number.isNaN(Number(max))) {
    uni.showToast({ title: '请输入有效最高价', icon: 'none' })
    return
  }
  if (min && max && Number(min) > Number(max)) {
    const tmp = min
    min = max
    max = tmp
  }
  priceMin.value = min
  priceMax.value = max
  province.value = draftProvince.value || '全国'
  filterVisible.value = false
  load()
}

async function load() {
  loading.value = true
  try {
    if (searchType.value === 'merchant') {
      const res = await api.merchants({
        page: 1,
        page_size: 50,
        keyword: keyword.value || undefined,
      })
      merchants.value = res.data?.items || []
      products.value = []
    } else {
      const res = await api.products({
        page: 1,
        page_size: 50,
        keyword: keyword.value || undefined,
        sort: sort.value,
        price_min: priceMin.value || undefined,
        price_max: priceMax.value || undefined,
        province: province.value && province.value !== '全国' ? province.value : undefined,
      })
      products.value = res.data?.items || []
      merchants.value = []
    }
  } catch (e) {
    products.value = []
    merchants.value = []
  } finally {
    loading.value = false
  }
}

onLoad((q) => {
  keyword.value = decodeURIComponent(q.keyword || '')
  searchType.value = q.type === 'merchant' ? 'merchant' : 'product'
  if (keyword.value) {
    addSearchHistory(keyword.value)
    if (searchType.value === 'product' && getToken()) {
      api.searchLog({ keyword: keyword.value }).catch(() => {})
    }
  }
  load()
})
</script>

<style scoped>
.page {
  min-height: 100vh;
  background: #f5f5f5;
}
.header {
  position: sticky;
  top: 0;
  z-index: 10;
  background: #fff;
  padding-top: env(safe-area-inset-top);
}
.nav {
  display: flex;
  align-items: center;
  gap: 12rpx;
  padding: 12rpx 20rpx 8rpx;
}
.back {
  width: 48rpx;
  height: 56rpx;
  line-height: 52rpx;
  text-align: center;
  font-size: 44rpx;
  color: #333;
  flex-shrink: 0;
}
.search-bar {
  flex: 1;
  height: 64rpx;
  background: #f5f5f5;
  border-radius: 32rpx;
  padding: 0 24rpx;
  display: flex;
  align-items: center;
}
.kw {
  font-size: 26rpx;
  color: #222;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.search-btn {
  flex-shrink: 0;
  background: #e1251b;
  color: #fff;
  font-size: 26rpx;
  height: 64rpx;
  line-height: 64rpx;
  padding: 0 24rpx;
  border-radius: 8rpx;
  font-weight: 600;
}
.sort-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8rpx 28rpx 16rpx;
}
.type-bar {
  padding: 0 20rpx;
}
.type-tabs {
  display: flex;
  gap: 16rpx;
  padding-bottom: 12rpx;
}
.type-tab {
  height: 52rpx;
  line-height: 52rpx;
  padding: 0 24rpx;
  border-radius: 26rpx;
  background: #f5f5f5;
  color: #666;
  font-size: 24rpx;
}
.type-tab.active {
  background: #fff5f4;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
.sort-btn {
  display: flex;
  align-items: center;
  gap: 8rpx;
  font-size: 26rpx;
  font-weight: 700;
  color: #e1251b;
}
.arrow {
  font-size: 22rpx;
  font-weight: 400;
}
.filter-btn {
  font-size: 26rpx;
  color: #666;
}
.filter-btn.on {
  color: #e1251b;
  font-weight: 600;
}
.list {
  padding: 16rpx;
}
.product-item {
  display: flex;
  gap: 16rpx;
  background: #fff;
  border-radius: 12rpx;
  padding: 20rpx;
  margin-bottom: 16rpx;
}
.merchant-item {
  display: flex;
  align-items: center;
  gap: 16rpx;
  background: #fff;
  border-radius: 12rpx;
  padding: 24rpx 20rpx;
  margin-bottom: 16rpx;
}
.merchant-avatar {
  width: 84rpx;
  height: 84rpx;
  border-radius: 12rpx;
  background: #e1251b;
  color: #fff;
  font-size: 32rpx;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.merchant-body {
  flex: 1;
  min-width: 0;
}
.merchant-name {
  display: block;
  font-size: 28rpx;
  color: #222;
  font-weight: 700;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.merchant-meta {
  display: block;
  margin-top: 10rpx;
  font-size: 22rpx;
  color: #999;
}
.merchant-enter {
  flex-shrink: 0;
  color: #e1251b;
  border: 1rpx solid #e1251b;
  border-radius: 24rpx;
  padding: 8rpx 18rpx;
  font-size: 22rpx;
}
.product-img {
  width: 180rpx;
  height: 180rpx;
  border-radius: 8rpx;
  flex-shrink: 0;
}
.placeholder {
  background: #ececec;
}
.product-info {
  flex: 1;
  min-width: 0;
}
.product-title {
  font-size: 28rpx;
  color: #333;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.product-desc {
  display: block;
  font-size: 22rpx;
  color: #999;
  margin-top: 8rpx;
}
.product-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: 16rpx;
}
.product-price {
  color: #e1251b;
  font-size: 32rpx;
  font-weight: 700;
}
.sold {
  font-size: 22rpx;
  color: #999;
}
.empty {
  text-align: center;
  color: #999;
  padding: 120rpx 0;
}
.mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.4);
  z-index: 30;
  display: flex;
  align-items: flex-end;
}
.panel {
  width: 100%;
  max-height: 75vh;
  overflow-y: auto;
  background: #fff;
  border-radius: 24rpx 24rpx 0 0;
  padding: 32rpx 28rpx;
  padding-bottom: calc(32rpx + env(safe-area-inset-bottom));
}
.panel-title {
  display: block;
  font-size: 30rpx;
  font-weight: 700;
  color: #222;
  margin-bottom: 24rpx;
}
.panel-title.sub {
  margin-top: 32rpx;
  margin-bottom: 16rpx;
}
.provinces {
  display: flex;
  flex-wrap: wrap;
  gap: 12rpx;
}
.chip {
  padding: 10rpx 20rpx;
  background: #f5f5f5;
  border-radius: 28rpx;
  font-size: 24rpx;
  color: #333;
}
.chip.active {
  background: #fff5f4;
  color: #e1251b;
  border: 1rpx solid #e1251b;
}
.price-row {
  display: flex;
  align-items: center;
  gap: 16rpx;
}
.price-input {
  flex: 1;
  height: 72rpx;
  background: #f5f5f5;
  border-radius: 12rpx;
  padding: 0 20rpx;
  font-size: 26rpx;
  text-align: center;
}
.dash {
  color: #999;
}
.ph {
  color: #bbb;
}
.panel-ops {
  display: flex;
  gap: 16rpx;
  margin-top: 32rpx;
}
.ghost,
.ok {
  flex: 1;
  height: 80rpx;
  line-height: 80rpx;
  text-align: center;
  border-radius: 40rpx;
  font-size: 28rpx;
}
.ghost {
  background: #f5f5f5;
  color: #333;
}
.ok {
  background: #e1251b;
  color: #fff;
  font-weight: 600;
}
</style>
