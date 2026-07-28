/** 可靠返回：有上一页则返回，否则回首页 */
export function safeBack(fallback = '/pages/index/index') {
  try {
    const pages = getCurrentPages()
    if (pages && pages.length > 1) {
      uni.navigateBack({
        delta: 1,
        fail: () => uni.reLaunch({ url: fallback }),
      })
      return
    }
  } catch (e) {
    // ignore
  }
  uni.reLaunch({ url: fallback })
}
