/** 预设头像色板，avatar 存 preset:0 ~ preset:5 */
export const AVATAR_PRESETS = [
  { id: 'preset:0', bg: '#FF6B35', label: '橙' },
  { id: 'preset:1', bg: '#4A90D9', label: '蓝' },
  { id: 'preset:2', bg: '#2ECC71', label: '绿' },
  { id: 'preset:3', bg: '#9B59B6', label: '紫' },
  { id: 'preset:4', bg: '#E74C3C', label: '红' },
  { id: 'preset:5', bg: '#F39C12', label: '黄' },
]

export function avatarStyle(avatar) {
  const found = AVATAR_PRESETS.find((p) => p.id === avatar)
  return { background: found ? found.bg : '#FFB020' }
}

export function avatarLetter(user) {
  const name = (user && (user.nickname || user.username)) || '?'
  return String(name).charAt(0).toUpperCase()
}

export const GENDER_LABEL = {
  male: '男',
  female: '女',
  secret: '保密',
}

export function maskPhone(phone) {
  const s = String(phone || '')
  if (s.length < 7) return s
  return s.slice(0, 3) + '****' + s.slice(-4)
}

export function formatMoney(v) {
  const n = Number(v || 0)
  return n.toFixed(2)
}
