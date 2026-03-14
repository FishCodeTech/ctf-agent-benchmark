import { useParams, useNavigate } from 'react-router-dom'
import { ArrowLeft, Bot, Terminal, Cpu } from 'lucide-react'
import { memo, useCallback } from 'react'

import { Button } from '@/components/ui/button'
import { AgentTerminal } from '@/components/Terminal/AgentTerminal'

// Header component
const LogsHeader = memo(function LogsHeader({ 
  runId, 
  onBack 
}: { 
  runId: string
  onBack: () => void 
}) {
  return (
    <div className="flex items-center gap-4 px-6 py-4 bg-[#0d0d12] border-b border-[#2a2b36]">
      <Button
        variant="ghost"
        size="icon"
        onClick={onBack}
        className="text-gray-400 hover:text-primary hover:bg-primary/10"
      >
        <ArrowLeft className="h-5 w-5" />
      </Button>

      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
          <Bot className="h-5 w-5 text-primary" />
        </div>
        <div>
          <h1 className="text-lg font-semibold font-['Exo_2'] text-white">Agent 运行日志</h1>
          <p className="text-xs text-gray-500 font-['JetBrains_Mono']">FULLSCREEN_LOG_VIEW</p>
        </div>
      </div>

      <div className="ml-auto flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#1a1b26] border border-[#2a2b36]">
        <Terminal className="h-3.5 w-3.5 text-gray-500" />
        <span className="font-['JetBrains_Mono'] text-xs text-gray-400 max-w-[300px] truncate">
          {runId}
        </span>
      </div>
    </div>
  )
})

// Invalid state component
const InvalidRunId = memo(function InvalidRunId({ onBack }: { onBack: () => void }) {
  return (
    <div className="h-screen flex items-center justify-center bg-[#0d0d12] relative isolate">
      {/* Background decorations */}
      <div className="fixed inset-0 -z-10 pointer-events-none overflow-hidden">
        <div className="absolute inset-0 grid-pattern opacity-50" />
        <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-primary/5 rounded-full blur-3xl" />
        <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-secondary/5 rounded-full blur-3xl" />
      </div>

      <div className="relative text-center">
        <div className="w-20 h-20 rounded-xl bg-muted/30 border border-border/50 flex items-center justify-center mx-auto mb-6">
          <Cpu className="h-10 w-10 text-muted-foreground/50" />
        </div>
        <h2 className="text-xl font-semibold font-['Exo_2'] text-foreground mb-2">无效的运行 ID</h2>
        <p className="text-sm text-muted-foreground font-['JetBrains_Mono'] mb-6">
          INVALID_RUN_ID_ERROR
        </p>
        <Button
          variant="outline"
          onClick={onBack}
          className="border-primary/50 text-primary hover:bg-primary/10 font-['Exo_2']"
        >
          <ArrowLeft className="h-4 w-4 mr-2" />
          返回挑战大厅
        </Button>
      </div>
    </div>
  )
})

export function AgentLogs() {
  const { runId } = useParams<{ runId: string }>()
  const navigate = useNavigate()

  const handleBack = useCallback(() => {
    navigate('/challenges')
  }, [navigate])

  if (!runId) {
    return <InvalidRunId onBack={handleBack} />
  }

  return (
    <div className="h-screen flex flex-col bg-[#0d0d12]">
      {/* Header */}
      <LogsHeader runId={runId} onBack={handleBack} />

      {/* Terminal - Full height */}
      <div className="flex-1 bg-[#0d0d12]" style={{ minHeight: 0, overflow: 'hidden' }}>
        <AgentTerminal runId={runId} showFullscreenButton={false} />
      </div>
    </div>
  )
}
