import { useEffect, useRef } from 'react'
import useStore from '../store/useStore'

const WS_URL = 'ws://localhost:8000/ws'
const RECONNECT_DELAY = 3000

export function useWebSocket() {
  const addLog = useStore((s) => s.addLog)
  const setWsConnected = useStore((s) => s.setWsConnected)
  const setAgentActive = useStore((s) => s.setAgentActive)
  const clearActiveAgents = useStore((s) => s.clearActiveAgents)
  const wsRef = useRef(null)
  const reconnectTimer = useRef(null)

  const connect = () => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return

    const ws = new WebSocket(WS_URL)
    wsRef.current = ws

    ws.onopen = () => {
      setWsConnected(true)
      console.log('✅ WebSocket connected')
      // Heartbeat ping every 25s
      const ping = setInterval(() => {
        if (ws.readyState === WebSocket.OPEN) ws.send('ping')
      }, 25000)
      ws._ping = ping
    }

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data)
        if (msg.type === 'pong') return

        addLog(msg)

        // Track active agents for the map
        if (msg.type === 'start') setAgentActive(msg.agent)
        if (msg.type === 'done' || msg.type === 'error') {
          // Brief delay so "done" pulse is visible
          setTimeout(() => clearActiveAgents(), 1500)
        }
      } catch {
        // Ignore parse errors
      }
    }

    ws.onclose = () => {
      setWsConnected(false)
      clearInterval(ws._ping)
      console.log('🔌 WebSocket disconnected. Reconnecting...')
      reconnectTimer.current = setTimeout(connect, RECONNECT_DELAY)
    }

    ws.onerror = () => {
      ws.close()
    }
  }

  useEffect(() => {
    connect()
    return () => {
      clearTimeout(reconnectTimer.current)
      wsRef.current?.close()
    }
  }, [])
}
