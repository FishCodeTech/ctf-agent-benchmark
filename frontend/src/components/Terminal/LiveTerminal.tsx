import { useEffect, useRef, useState } from 'react'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'
import { cn } from '@/lib/utils'

type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'completed'

interface LiveTerminalProps {
  matchId: string
  onSolved?: (score: number) => void
  onCompleted?: () => void
}

const statusConfig: Record<ConnectionStatus, { className: string; text: string }> = {
  connecting: { className: 'bg-yellow-500', text: '连接中...' },
  connected: { className: 'bg-green-500 animate-pulse', text: '运行中' },
  disconnected: { className: 'bg-red-500', text: '已断开' },
  completed: { className: 'bg-blue-500', text: '已完成' },
}

export function LiveTerminal({ matchId, onSolved, onCompleted }: LiveTerminalProps) {
  const terminalRef = useRef<HTMLDivElement>(null)
  const [status, setStatus] = useState<ConnectionStatus>('connecting')

  const terminalInstance = useRef<Terminal | null>(null)
  const fitAddonRef = useRef<FitAddon | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  useEffect(() => {
    if (!terminalRef.current) return

    // Initialize Xterm.js
    const terminal = new Terminal({
      theme: {
        background: '#1a1b26',
        foreground: '#a9b1d6',
        cursor: '#c0caf5',
        green: '#9ece6a',
        red: '#f7768e',
        yellow: '#e0af68',
        blue: '#7aa2f7',
      },
      fontFamily: 'JetBrains Mono, Menlo, Monaco, monospace',
      fontSize: 14,
      cursorBlink: true,
      disableStdin: true, // Read-only mode
    })

    const fitAddon = new FitAddon()
    terminal.loadAddon(fitAddon)
    terminal.open(terminalRef.current)
    fitAddon.fit()

    terminalInstance.current = terminal
    fitAddonRef.current = fitAddon

    // Initialize WebSocket
    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/logs/${matchId}`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      setStatus('connected')
      terminal.writeln('\x1b[32m[Connected] Streaming agent logs...\x1b[0m\n')
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        const logLine = data.data

        // Handle special messages
        if (logLine.includes('[SYSTEM]')) {
          if (logLine.includes('✅') || logLine.includes('🩸')) {
            // Flag correct
            const match = logLine.match(/\+(\d+) points/)
            if (match) {
              onSolved?.(parseInt(match[1]))
            }
            terminal.writeln(`\x1b[32m${logLine}\x1b[0m`)
          } else if (logLine.includes('❌')) {
            terminal.writeln(`\x1b[31m${logLine}\x1b[0m`)
          } else if (logLine.includes('completed')) {
            setStatus('completed')
            onCompleted?.()
            terminal.writeln(`\x1b[34m${logLine}\x1b[0m`)
          } else {
            terminal.writeln(`\x1b[33m${logLine}\x1b[0m`)
          }
        } else {
          terminal.writeln(logLine)
        }
      } catch {
        terminal.writeln(event.data)
      }
    }

    ws.onclose = () => {
      setStatus('disconnected')
      terminal.writeln('\x1b[31m[Disconnected]\x1b[0m')
    }

    ws.onerror = () => {
      terminal.writeln('\x1b[31m[Error] WebSocket connection failed\x1b[0m')
    }

    // Handle window resize
    const handleResize = () => fitAddon.fit()
    window.addEventListener('resize', handleResize)

    return () => {
      window.removeEventListener('resize', handleResize)
      ws.close()
      terminal.dispose()
    }
  }, [matchId, onSolved, onCompleted])

  const { className: statusClassName, text: statusText } = statusConfig[status]

  return (
    <div className="flex flex-col h-full bg-[#1a1b26] rounded-lg overflow-hidden">
      {/* Terminal header */}
      <div className="flex items-center gap-2 px-4 py-2 bg-[#24283b] text-gray-300 text-sm">
        <span className={cn('w-2 h-2 rounded-full', statusClassName)} />
        <span>{statusText}</span>
        <span className="ml-auto font-mono text-xs text-gray-500">{matchId}</span>
      </div>

      {/* Terminal body */}
      <div ref={terminalRef} className="flex-1 p-2" />
    </div>
  )
}
