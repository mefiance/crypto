import { useEffect, useRef, useState } from 'react'
import type { MarketSnapshot } from './types.ts'

export type SocketStatus = 'connecting' | 'connected' | 'disconnected'

const MAX_HISTORY_POINTS = 40

function isNonEmptySnapshot(data: unknown): data is MarketSnapshot {
  if (!data || typeof data !== 'object') return false
  const record = data as Record<string, unknown>
  return Array.isArray(record.binance) && Array.isArray(record.bybit)
}

export function useMarketSocket() {
  const [snapshot, setSnapshot] = useState<MarketSnapshot | null>(null)
  const [status, setStatus] = useState<SocketStatus>('connecting')
  const [history, setHistory] = useState<Record<string, number[]>>({})
  const [lastUpdated, setLastUpdated] = useState<string | null>(null)
  const reconnectTimer = useRef<number | null>(null)

  useEffect(() => {
    let unmounted = false
    let ws: WebSocket | null = null

    const applySnapshot = (next: MarketSnapshot) => {
      if (unmounted) return
      setSnapshot(next)
      setLastUpdated(new Date().toLocaleTimeString())
      setHistory((prev) => {
        const updated: Record<string, number[]> = { ...prev }
        for (const tick of next.binance) {
          const series = updated[tick.symbol] ?? []
          updated[tick.symbol] = [...series.slice(-(MAX_HISTORY_POINTS - 1)), tick.price]
        }
        return updated
      })
    }

    fetch('/api/snapshot')
      .then((res) => (res.ok ? res.json() : null))
      .then((data: unknown) => {
        if (isNonEmptySnapshot(data)) {
          applySnapshot(data)
        }
      })
      .catch(() => {
        // Initial fetch is best-effort; WebSocket will stream once ready.
      })

    const connect = () => {
      if (unmounted) return
      setStatus('connecting')

      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const wsUrl = import.meta.env.VITE_WS_URL ?? `${protocol}//${window.location.host}/ws`
      ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        if (!unmounted) setStatus('connected')
      }

      ws.onmessage = (event: MessageEvent<string>) => {
        try {
          const parsed: unknown = JSON.parse(event.data)
          if (isNonEmptySnapshot(parsed)) {
            applySnapshot(parsed)
          }
        } catch {
          // Ignore malformed messages
        }
      }

      ws.onclose = () => {
        if (unmounted) return
        setStatus('disconnected')
        reconnectTimer.current = window.setTimeout(connect, 2500)
      }

      ws.onerror = () => {
        ws?.close()
      }
    }

    connect()

    return () => {
      unmounted = true
      if (reconnectTimer.current !== null) {
        window.clearTimeout(reconnectTimer.current)
      }
      ws?.close()
    }
  }, [])

  return { snapshot, status, history, lastUpdated }
}
