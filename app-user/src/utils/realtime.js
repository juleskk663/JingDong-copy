import { BASE_URL, getToken } from './request.js'

export function realtimeUrl() {
  const base = String(BASE_URL || '').replace(/\/$/, '')
  const ws = base.startsWith('https') ? base.replace(/^https/, 'wss') : base.replace(/^http/, 'ws')
  return `${ws}/ws?token=${encodeURIComponent(getToken())}`
}

/** 订阅客服/商家消息推送，返回取消函数。断线会自动重连。 */
export function subscribeRealtime(onEvent) {
  let task = null
  let stopped = false
  let retryTimer = null
  let pingTimer = null

  function clearPing() {
    if (pingTimer) {
      clearInterval(pingTimer)
      pingTimer = null
    }
  }

  function closeTask() {
    clearPing()
    if (!task) return
    const current = task
    task = null
    try {
      current.close()
    } catch (e) {
      // ignore
    }
  }

  function handlePayload(raw) {
    if (!raw) return
    try {
      const data = typeof raw === 'string' ? JSON.parse(raw) : raw
      if (!data || !data.type || data.type === 'pong') return
      onEvent(data)
    } catch (e) {
      // ignore
    }
  }

  function scheduleReconnect() {
    if (stopped || retryTimer) return
    retryTimer = setTimeout(() => {
      retryTimer = null
      connect()
    }, 1000)
  }

  function bindTask(socket) {
    if (!socket || typeof socket.onMessage !== 'function') return false
    socket.onOpen(() => {
      clearPing()
      pingTimer = setInterval(() => {
        try {
          socket.send({ data: 'ping' })
        } catch (e) {
          // ignore
        }
      }, 20000)
    })
    socket.onMessage((res) => handlePayload(res && res.data))
    socket.onClose(() => {
      if (task === socket) task = null
      clearPing()
      scheduleReconnect()
    })
    socket.onError(() => {
      try {
        socket.close()
      } catch (e) {
        // ignore
      }
    })
    return true
  }

  function connect() {
    closeTask()
    if (stopped || !getToken()) return
    const socket = uni.connectSocket({
      url: realtimeUrl(),
      complete: () => {},
    })
    task = socket
    if (!bindTask(socket)) {
      scheduleReconnect()
    }
  }

  connect()

  return () => {
    stopped = true
    if (retryTimer) {
      clearTimeout(retryTimer)
      retryTimer = null
    }
    closeTask()
  }
}
