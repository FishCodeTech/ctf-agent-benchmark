import { useEffect, useRef, useState, useCallback, memo } from 'react'
import { useNavigate } from 'react-router-dom'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'
import { Maximize2, Terminal as TerminalIcon } from 'lucide-react'
import { cn } from '@/lib/utils'

type ConnectionStatus = 'connecting' | 'connected' | 'disconnected' | 'completed'

interface AgentTerminalProps {
  runId: string
  onCompleted?: () => void
  showFullscreenButton?: boolean
}

const statusConfig: Record<ConnectionStatus, { className: string; text: string; dotClass: string }> = {
  connecting: { 
    className: 'text-amber-400', 
    text: '连接中...', 
    dotClass: 'bg-amber-400 animate-pulse' 
  },
  connected: { 
    className: 'text-emerald-400', 
    text: '运行中', 
    dotClass: 'bg-emerald-400 pulse-dot' 
  },
  disconnected: { 
    className: 'text-red-400', 
    text: '已断开', 
    dotClass: 'bg-red-400' 
  },
  completed: { 
    className: 'text-primary', 
    text: '已完成', 
    dotClass: 'bg-primary' 
  },
}

// Memoized terminal header component
const TerminalHeader = memo(function TerminalHeader({
  status,
  runId,
  showFullscreenButton,
  onFullscreen,
}: {
  status: ConnectionStatus
  runId: string
  showFullscreenButton: boolean
  onFullscreen: () => void
}) {
  const { className, text, dotClass } = statusConfig[status]

  return (
    <div className="flex items-center gap-3 px-4 py-2 bg-[#1a1b26] border-b border-[#2a2b36] flex-shrink-0">
      {/* Terminal icon and status */}
      <div className="flex items-center gap-2 flex-shrink-0">
        <TerminalIcon className="h-4 w-4 text-primary" />
        <span className={cn('w-2 h-2 rounded-full', dotClass)} />
        <span className={cn('text-sm font-medium font-["Exo_2"]', className)}>
          {text}
        </span>
      </div>

      {/* Run ID */}
      <span className="ml-auto font-['JetBrains_Mono'] text-[10px] text-gray-500 truncate max-w-[150px] md:max-w-[300px]">
        {runId}
      </span>

      {/* Fullscreen button */}
      {showFullscreenButton && (
        <button
          type="button"
          className="flex items-center justify-center h-7 w-7 rounded-md text-gray-400 hover:text-primary hover:bg-primary/10 transition-colors flex-shrink-0 cursor-pointer"
          onClick={onFullscreen}
          title="全屏显示"
        >
          <Maximize2 className="h-4 w-4" />
        </button>
      )}
    </div>
  )
})

export function AgentTerminal({ runId, onCompleted, showFullscreenButton = true }: AgentTerminalProps) {
  const terminalRef = useRef<HTMLDivElement>(null)
  const [status, setStatus] = useState<ConnectionStatus>('connecting')
  const navigate = useNavigate()

  const terminalInstance = useRef<Terminal | null>(null)
  const fitAddonRef = useRef<FitAddon | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  // Memoized fullscreen handler
  const handleFullscreen = useCallback(() => {
    navigate(`/agent-logs/${runId}`)
  }, [navigate, runId])

  useEffect(() => {
    if (!terminalRef.current) return

    // Initialize Xterm.js with cyberpunk theme
    const terminal = new Terminal({
      theme: {
        background: '#0d0d12',
        foreground: '#e8eaed',
        cursor: '#00f5d4',
        cursorAccent: '#0d0d12',
        selectionBackground: '#00f5d440',
        selectionForeground: '#e8eaed',
        black: '#0d0d12',
        red: '#ff4444',
        green: '#39ff14',
        yellow: '#ffd700',
        blue: '#00f5d4',
        magenta: '#9945ff',
        cyan: '#00f5d4',
        white: '#e8eaed',
        brightBlack: '#4a4a5a',
        brightRed: '#ff6b6b',
        brightGreen: '#6bff6b',
        brightYellow: '#ffeb3b',
        brightBlue: '#64ffda',
        brightMagenta: '#bb86fc',
        brightCyan: '#64ffda',
        brightWhite: '#ffffff',
      },
      fontFamily: 'JetBrains Mono, Menlo, Monaco, Consolas, monospace',
      fontSize: 13,
      lineHeight: 1.4,
      letterSpacing: 0.5,
      cursorBlink: true,
      cursorStyle: 'bar',
      disableStdin: true,
      scrollback: 10000,
      allowTransparency: false,
    })

    const fitAddon = new FitAddon()
    terminal.loadAddon(fitAddon)
    terminal.open(terminalRef.current)
    
    // Fit terminal to container
    setTimeout(() => {
      try {
        fitAddon.fit()
      } catch (e) {
        console.warn('Xterm fit failed', e)
      }
    }, 0)

    terminalInstance.current = terminal
    fitAddonRef.current = fitAddon

    // Welcome message
    terminal.writeln('\x1b[36m╔══════════════════════════════════════════════════════════════╗\x1b[0m')
    terminal.writeln('\x1b[36m║\x1b[0m  \x1b[1;32mLLM Agent Benchmark\x1b[0m - Terminal Connection                    \x1b[36m║\x1b[0m')
    terminal.writeln('\x1b[36m╚══════════════════════════════════════════════════════════════╝\x1b[0m')
    terminal.writeln('')

    // Initialize WebSocket
    const wsUrl = `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/agent-logs/${runId}`
    const ws = new WebSocket(wsUrl)
    wsRef.current = ws

    ws.onopen = () => {
      setStatus('connected')
      terminal.writeln('\x1b[32m● [CONNECTED]\x1b[0m Agent 日志流已连接\n')
    }

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        const logLine = data.data

        // Handle special messages with styled output
        if (logLine.includes('[SYSTEM]')) {
          if (logLine.includes('exited') || logLine.includes('completed')) {
            setStatus('completed')
            onCompleted?.()
            terminal.writeln(`\x1b[34m● ${logLine}\x1b[0m`)
          } else if (logLine.includes('✅') || logLine.includes('Solved')) {
            terminal.writeln(`\x1b[32m✓ ${logLine}\x1b[0m`)
          } else if (logLine.includes('❌') || logLine.includes('Error')) {
            terminal.writeln(`\x1b[31m✗ ${logLine}\x1b[0m`)
          } else {
            terminal.writeln(`\x1b[33m◆ ${logLine}\x1b[0m`)
          }
        } else {
          terminal.writeln(logLine)
        }
        
        // Auto scroll to bottom
        terminal.scrollToBottom()
      } catch {
        terminal.writeln(event.data)
        terminal.scrollToBottom()
      }
    }

    ws.onclose = () => {
      setStatus((prev) => prev === 'completed' ? 'completed' : 'disconnected')
      terminal.writeln('\n\x1b[31m● [DISCONNECTED]\x1b[0m 连接已断开')
    }

    ws.onerror = () => {
      terminal.writeln('\x1b[31m✗ [ERROR]\x1b[0m WebSocket 连接失败')
    }

    // Use ResizeObserver for more reliable fitting
    const resizeObserver = new ResizeObserver(() => {
      if (fitAddonRef.current && terminalInstance.current) {
        try {
          fitAddonRef.current.fit()
        } catch (e) {
          console.warn('Xterm fit failed', e)
        }
      }
    })

    if (terminalRef.current) {
      resizeObserver.observe(terminalRef.current)
    }

    return () => {
      resizeObserver.disconnect()
      ws.close()
      terminal.dispose()
    }
  }, [runId, onCompleted])

  return (
    <div className="flex flex-col h-full w-full bg-[#0d0d12] rounded-lg border border-[#2a2b36]">
      {/* Terminal header */}
      <TerminalHeader
        status={status}
        runId={runId}
        showFullscreenButton={showFullscreenButton}
        onFullscreen={handleFullscreen}
      />

      {/* Terminal body */}
      <div 
        ref={terminalRef} 
        className="flex-1 w-full"
        style={{ minHeight: 0 }}
      />
    </div>
  )
}
