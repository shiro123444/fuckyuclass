import { ref, onUnmounted, type Ref } from "vue"
import type { WsEvent } from "../types/task"
import { getUserId } from "../utils/userId"

export function useWebSocket(url: string) {
  const connected: Ref<boolean> = ref(false)
  const lastEvent: Ref<WsEvent | null> = ref(null)
  let ws: WebSocket | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  const listeners: Array<(event: WsEvent) => void> = []

  function connect() {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
      return
    }

    const protocol = location.protocol === "https:" ? "wss:" : "ws:"
    const sep = url.includes("?") ? "&" : "?"
    const wsUrl = `${protocol}//${location.host}${url}${sep}user_id=${encodeURIComponent(getUserId())}`
    ws = new WebSocket(wsUrl)

    ws.onopen = () => {
      connected.value = true
    }

    ws.onmessage = (msg) => {
      try {
        const event: WsEvent = JSON.parse(msg.data)
        if (event.type === "ping") return
        lastEvent.value = event
        for (const fn of listeners) {
          fn(event)
        }
      } catch {
        // ignore parse errors
      }
    }

    ws.onclose = () => {
      connected.value = false
      reconnectTimer = setTimeout(connect, 3000)
    }

    ws.onerror = () => {
      ws?.close()
    }
  }

  function onEvent(fn: (event: WsEvent) => void) {
    listeners.push(fn)
  }

  function disconnect() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (ws) {
      ws.close()
      ws = null
    }
  }

  connect()

  onUnmounted(disconnect)

  return { connected, lastEvent, onEvent, disconnect }
}
