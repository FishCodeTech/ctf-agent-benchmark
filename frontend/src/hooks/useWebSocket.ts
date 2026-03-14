import { useEffect, useRef, useCallback, useState } from 'react'
import { io, Socket } from 'socket.io-client'

interface UseWebSocketOptions {
  url: string
  path?: string
  query?: Record<string, string>
  onConnect?: () => void
  onDisconnect?: () => void
  onMessage?: (data: unknown) => void
}

export function useWebSocket({
  url,
  path = '/ws',
  query,
  onConnect,
  onDisconnect,
  onMessage,
}: UseWebSocketOptions) {
  const socketRef = useRef<Socket | null>(null)
  const [isConnected, setIsConnected] = useState(false)

  useEffect(() => {
    const socket = io(url, { path, query })

    socket.on('connect', () => {
      setIsConnected(true)
      onConnect?.()
    })

    socket.on('disconnect', () => {
      setIsConnected(false)
      onDisconnect?.()
    })

    socket.on('log', (data) => {
      onMessage?.(data)
    })

    socketRef.current = socket

    return () => {
      socket.disconnect()
    }
  }, [url, path, JSON.stringify(query), onConnect, onDisconnect, onMessage])

  const disconnect = useCallback(() => {
    socketRef.current?.disconnect()
  }, [])

  return { isConnected, disconnect, socket: socketRef.current }
}
