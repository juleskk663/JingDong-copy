export const products = [
  {
    id: 1,
    title: 'ON 金标乳清蛋白粉 美国进口 健身增肌 5磅',
    tag: '自营',
    tagType: 'self',
    desc: '健身更给力',
    badges: ['包邮', '免费上门退换'],
    price: '764.70',
    originalPrice: '899.00',
    couponText: '新人红包 1.8元',
    sold: '2000+',
    shop: {
      name: 'UASports 健身工作室',
      score: '4.0',
      tag: '退货率低于 99% 同行',
      scores: [
        { label: '评价', value: '9.5', high: true },
        { label: '物流', value: '8.5', high: false },
        { label: '售后', value: '8.7', high: false },
        { label: '咨询', value: '7.5', high: false },
      ],
    },
  },
  {
    id: 2,
    title: 'Apple iPhone 16 Pro Max 256GB 原色钛金属',
    tag: '自营',
    tagType: 'self',
    desc: 'A18 Pro 芯片',
    badges: ['24期免息', '以旧换新'],
    price: '9999.00',
    originalPrice: '10999.00',
    couponText: '限时优惠 500元',
    sold: '5000+',
    shop: {
      name: '京东自营旗舰店',
      score: '4.9',
      tag: '退货率低于 99% 同行',
      scores: [
        { label: '评价', value: '9.8', high: true },
        { label: '物流', value: '9.6', high: true },
        { label: '售后', value: '9.5', high: true },
        { label: '咨询', value: '9.2', high: true },
      ],
    },
  },
  {
    id: 3,
    title: 'SK-II 神仙水 230ml 护肤精华露 进口',
    tag: '全球购',
    tagType: 'global',
    desc: '经典护肤',
    badges: ['正品保障', '跨境直邮'],
    price: '899.00',
    originalPrice: '1190.00',
    couponText: '满800减80',
    sold: '8000+',
    shop: {
      name: 'SK-II京东自营旗舰店',
      score: '4.8',
      tag: '退货率低于 99% 同行',
      scores: [
        { label: '评价', value: '9.6', high: true },
        { label: '物流', value: '9.0', high: true },
        { label: '售后', value: '9.1', high: true },
        { label: '咨询', value: '8.8', high: false },
      ],
    },
  },
  {
    id: 4,
    title: '美的 空气炸锅 5L 家用大容量 多功能',
    tag: '自营',
    tagType: 'self',
    desc: '少油健康',
    badges: ['7天无理由', '京东配送'],
    price: '199.00',
    originalPrice: '299.00',
    couponText: '新人专享价',
    sold: '1万+',
    shop: {
      name: '美的京东自营旗舰店',
      score: '4.7',
      tag: '退货率低于 99% 同行',
      scores: [
        { label: '评价', value: '9.4', high: true },
        { label: '物流', value: '9.3', high: true },
        { label: '售后', value: '9.0', high: true },
        { label: '咨询', value: '8.5', high: false },
      ],
    },
  },
  {
    id: 5,
    title: '三只松鼠 坚果大礼包 1500g 混合装',
    tag: '自营',
    tagType: 'self',
    desc: '年货必备',
    badges: ['满减', '次日达'],
    price: '89.90',
    originalPrice: '128.00',
    couponText: '满80减10',
    sold: '3万+',
    shop: {
      name: '三只松鼠京东自营旗舰店',
      score: '4.6',
      tag: '退货率低于 99% 同行',
      scores: [
        { label: '评价', value: '9.3', high: true },
        { label: '物流', value: '9.1', high: true },
        { label: '售后', value: '8.9', high: false },
        { label: '咨询', value: '8.2', high: false },
      ],
    },
  },
]

export function getProductById(id) {
  return products.find((item) => item.id === id) || null
}

export function getAllProducts() {
  return products
}

/** 同店其他商品（排除当前商品） */
export function getShopProducts(currentId, limit = 6) {
  return products.filter((item) => item.id !== currentId).slice(0, limit)
}
