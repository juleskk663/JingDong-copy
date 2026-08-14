const HISTORY_KEY = 'search_history'
const MAX_HISTORY = 10

export function getSearchHistory() {
  const raw = uni.getStorageSync(HISTORY_KEY)
  return Array.isArray(raw) ? raw : []
}

export function addSearchHistory(keyword) {
  const k = String(keyword || '').trim()
  if (!k) return getSearchHistory()
  const next = [k, ...getSearchHistory().filter((x) => x !== k)].slice(0, MAX_HISTORY)
  uni.setStorageSync(HISTORY_KEY, next)
  return next
}

export function clearSearchHistory() {
  uni.removeStorageSync(HISTORY_KEY)
  return []
}
