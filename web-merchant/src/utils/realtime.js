export function connectRealtime(token, onEvent) {
  if (!token) return () => {}
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  const url = `${proto}://${location.host}/api/v1/ws?token=${encodeURIComponent(token)}`
  let ws = null
  let stopped = false
  let retryTimer = null
  let pingTimer = null

  function clearPing() {
    if (pingTimer) {
      clearInterval(pingTimer)
      pingTimer = null
    }
  }

  function open() {
    if (stopped) return
    ws = new WebSocket(url)
    ws.onopen = () => {
      clearPing()
      pingTimer = setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) ws.send('ping')
      }, 20000)
    }
    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        if (data && data.type && data.type !== 'pong') onEvent(data)
      } catch (err) {
        // ignore
      }
    }
    ws.onclose = () => {
      clearPing()
      if (!stopped) retryTimer = setTimeout(open, 1000)
    }
    ws.onerror = () => {
      try {
        ws && ws.close()
      } catch (err) {
        // ignore
      }
    }
  }

  open()
  return () => {
    stopped = true
    if (retryTimer) clearTimeout(retryTimer)
    clearPing()
    try {
      ws && ws.close()
    } catch (err) {
      // ignore
    }
  }
}
