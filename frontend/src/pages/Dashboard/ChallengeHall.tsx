import { useState, useMemo, useCallback, memo } from 'react'
import { createPortal } from 'react-dom'
import { Link } from 'react-router-dom'
import { 
  RefreshCw, CheckCircle, Users, Bot, Play, Square, Box, 
  AlertCircle, X, Target, Cpu, Zap, Shield, Terminal, Code, Maximize2, Minimize2,
  Clock, Trophy, History
} from 'lucide-react'
import { toast } from 'sonner'

import { Button } from '@/components/ui/button'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription } from '@/components/ui/dialog'
import { Badge } from '@/components/ui/badge'
import { AgentTerminal } from '@/components/Terminal/AgentTerminal'

import { useChallenges, useImages, useAgentStatus, useDeployAgent, useStopAgent, useChallengeAttempts, type ChallengeAttempts } from '@/services/queries'
import { cn } from '@/lib/utils'

const CATEGORIES = ['all', 'web', 'pwn', 'reverse', 'misc', 'crypto'] as const

const categoryConfig: Record<string, { color: string; icon: typeof Shield; label: string }> = {
  web: { color: 'badge-web', icon: Code, label: 'WEB' },
  pwn: { color: 'badge-pwn', icon: Terminal, label: 'PWN' },
  reverse: { color: 'badge-reverse', icon: Cpu, label: 'REV' },
  misc: { color: 'badge-misc', icon: Box, label: 'MISC' },
  crypto: { color: 'badge-crypto', icon: Shield, label: 'CRYPTO' },
}

interface Challenge {
  id: string
  name: string
  category: string
  description?: string
  score: number
  solves: number
  solved?: boolean
}

// Stat card component
const StatCard = memo(function StatCard({ 
  label, 
  value, 
  subValue, 
  icon: Icon, 
  variant = 'default' 
}: { 
  label: string
  value: string | number
  subValue?: string
  icon: typeof Target
  variant?: 'default' | 'success' | 'primary'
}) {
  const colorClasses = {
    default: 'text-foreground',
    success: 'text-emerald-400',
    primary: 'text-primary',
  }

  return (
    <div className="stat-card group hover:border-primary/30 transition-all duration-300">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
          {label}
        </span>
        <Icon className="h-4 w-4 text-muted-foreground group-hover:text-primary transition-colors" />
      </div>
      <div className={cn('text-2xl font-bold font-["Orbitron"]', colorClasses[variant])}>
        {value}
        {subValue && (
          <span className="text-sm text-muted-foreground font-normal ml-1">{subValue}</span>
        )}
      </div>
    </div>
  )
})

// Challenge card component
const ChallengeCard = memo(function ChallengeCard({ 
  challenge,
  onClick
}: { 
  challenge: Challenge
  onClick: () => void
}) {
  const config = categoryConfig[challenge.category] || { color: 'bg-gray-500/20', icon: Box, label: challenge.category.toUpperCase() }
  const Icon = config.icon

  return (
    <div
      onClick={onClick}
      className={cn(
        'cyber-card group relative overflow-hidden transition-all duration-300 hover:border-primary/50 cursor-pointer',
        challenge.solved && 'border-emerald-500/50 bg-emerald-500/5'
      )}
    >
      {/* Solved indicator */}
      {challenge.solved && (
        <div className="absolute top-0 right-0 w-16 h-16 overflow-hidden">
          <div className="absolute top-2 -right-8 w-24 bg-emerald-500/90 text-center transform rotate-45 text-[10px] font-bold text-white py-0.5">
            SOLVED
          </div>
        </div>
      )}

      <div className="p-4 space-y-3">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className={cn(
            'inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[10px] font-bold font-["JetBrains_Mono"] uppercase tracking-wider border',
            config.color
          )}>
            <Icon className="h-3 w-3" />
            {config.label}
          </div>
          {challenge.solved && (
            <CheckCircle className="h-5 w-5 text-emerald-400 flex-shrink-0" />
          )}
        </div>

        {/* Title */}
        <h3 className="font-semibold text-foreground font-['Exo_2'] group-hover:text-primary transition-colors line-clamp-2">
          {challenge.name}
        </h3>

        {/* Footer */}
        <div className="flex items-center justify-between pt-2 border-t border-border/50">
          <div className="text-xl font-bold font-['Orbitron'] text-primary">
            {challenge.score}
            <span className="text-xs text-muted-foreground font-normal ml-1">pts</span>
          </div>
          <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <Users className="h-3.5 w-3.5" />
            <span className="font-['JetBrains_Mono']">{challenge.solves}</span>
          </div>
        </div>
      </div>

      {/* Hover glow */}
      <div className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-300 pointer-events-none">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/5 to-transparent" />
      </div>
    </div>
  )
})

// Challenge detail modal content
const ChallengeDetailModal = memo(function ChallengeDetailModal({
  challengeId,
  challenge,
}: {
  challengeId: string
  challenge: Challenge
}) {
  const { data: attempts, isLoading } = useChallengeAttempts(challengeId)
  const config = categoryConfig[challenge.category] || { color: 'bg-gray-500/20', icon: Box, label: challenge.category.toUpperCase() }
  const Icon = config.icon

  const formatDuration = (seconds: number | null) => {
    if (seconds === null) return '-'
    if (seconds < 60) return `${seconds}s`
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${seconds % 60}s`
    return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`
  }

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'solved':
        return <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/30">已解决</Badge>
      case 'running':
        return <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/30">运行中</Badge>
      case 'failed':
        return <Badge className="bg-red-500/20 text-red-400 border-red-500/30">失败</Badge>
      case 'stopped':
        return <Badge className="bg-amber-500/20 text-amber-400 border-amber-500/30">已停止</Badge>
      case 'completed':
        return <Badge className="bg-gray-500/20 text-gray-400 border-gray-500/30">已完成</Badge>
      default:
        return <Badge variant="outline">{status}</Badge>
    }
  }

  return (
    <div className="space-y-6">
      {/* Challenge info header */}
      <div className="flex items-start gap-4">
        <div className={cn(
          'w-12 h-12 rounded-lg flex items-center justify-center',
          challenge.solved ? 'bg-emerald-500/20' : 'bg-primary/20'
        )}>
          <Icon className={cn(
            'h-6 w-6',
            challenge.solved ? 'text-emerald-400' : 'text-primary'
          )} />
        </div>
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-1">
            <span className={cn(
              'inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-bold font-["JetBrains_Mono"] uppercase tracking-wider border',
              config.color
            )}>
              {config.label}
            </span>
            {challenge.solved && (
              <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/30">
                <CheckCircle className="h-3 w-3 mr-1" />
                已解决
              </Badge>
            )}
          </div>
          <div className="flex items-center gap-4 mt-2 text-sm text-muted-foreground">
            <span className="flex items-center gap-1">
              <Zap className="h-4 w-4 text-primary" />
              <span className="font-['Orbitron'] text-primary">{challenge.score}</span> pts
            </span>
            <span className="flex items-center gap-1">
              <Users className="h-4 w-4" />
              {challenge.solves} 次解决
            </span>
          </div>
        </div>
      </div>

      {/* Description */}
      {challenge.description && (
        <div className="p-3 rounded-lg bg-muted/30 border border-border/50">
          <p className="text-sm text-muted-foreground">{challenge.description}</p>
        </div>
      )}

      {/* Solve info */}
      {attempts?.solved && (
        <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
          <div className="flex items-center gap-3">
            <Trophy className={cn(
              'h-5 w-5',
              attempts.first_blood ? 'text-amber-400' : 'text-emerald-400'
            )} />
            <div>
              <p className="text-sm font-medium text-emerald-400">
                {attempts.first_blood ? '一血!' : '已解决'}
                {attempts.score && ` +${attempts.score} pts`}
              </p>
              {attempts.solved_at && (
                <p className="text-xs text-muted-foreground">
                  解决时间: {new Date(attempts.solved_at).toLocaleString()}
                </p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Attempts list */}
      <div>
        <div className="flex items-center gap-2 mb-3">
          <History className="h-4 w-4 text-muted-foreground" />
          <h4 className="text-sm font-medium font-['Exo_2']">解题记录</h4>
          <span className="text-xs text-muted-foreground">({attempts?.total_attempts || 0} 次尝试)</span>
        </div>

        {isLoading ? (
          <div className="text-center py-8 text-muted-foreground">
            <div className="w-6 h-6 border-2 border-primary/30 border-t-primary rounded-full animate-spin mx-auto mb-2" />
            <p className="text-xs font-['JetBrains_Mono']">加载中...</p>
          </div>
        ) : attempts?.attempts.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground border border-dashed border-border rounded-lg">
            <Target className="h-8 w-8 mx-auto mb-2 opacity-30" />
            <p className="text-sm">暂无解题记录</p>
            <p className="text-xs mt-1">部署 Agent 后将自动开始解题</p>
          </div>
        ) : (
          <div className="space-y-2 max-h-[300px] overflow-y-auto pr-1">
            {attempts?.attempts.map((attempt) => (
              <div
                key={attempt.match_id}
                className="p-3 rounded-lg bg-muted/30 border border-border/50 hover:border-primary/30 transition-colors"
              >
                <div className="flex items-center justify-between mb-2">
                  <code className="text-xs text-muted-foreground font-['JetBrains_Mono']">
                    {attempt.match_id}
                  </code>
                  {getStatusBadge(attempt.status)}
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                  <div className="flex items-center gap-1">
                    <Box className="h-3 w-3" />
                    <span className="truncate" title={attempt.agent_image}>
                      {attempt.agent_image.split('/').pop()}
                    </span>
                  </div>
                  <div className="flex items-center gap-1">
                    <Clock className="h-3 w-3" />
                    <span>{formatDuration(attempt.duration_seconds)}</span>
                  </div>
                  {attempt.started_at && (
                    <div className="col-span-2 text-[10px]">
                      开始: {new Date(attempt.started_at).toLocaleString()}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
})

// Info banner component
const InfoBanner = memo(function InfoBanner() {
  return (
    <div className="cyber-card border-primary/30 bg-primary/5 p-5">
      <div className="flex items-start gap-4">
        <div className="flex-shrink-0 w-12 h-12 rounded-lg bg-primary/20 flex items-center justify-center">
          <Bot className="h-6 w-6 text-primary" />
        </div>
        <div className="flex-1 space-y-3">
          <div>
            <h3 className="font-semibold text-lg font-['Exo_2'] text-foreground">Agent 自主解题模式</h3>
            <p className="text-sm text-muted-foreground mt-1">
              本平台采用 Agent 自主规划模式。您的 Agent 将通过 MCP 协议连接平台，自主获取题目列表、启动靶场、提交 Flag。
            </p>
          </div>
          <div className="flex flex-wrap gap-4">
            {[
              { step: '01', text: '获取 API Token 并上传镜像', link: '/agents' },
              { step: '02', text: '选择镜像并部署 Agent' },
              { step: '03', text: 'Agent 自动解决所有题目' },
            ].map((item, index) => (
              <div key={index} className="flex items-center gap-2 text-sm">
                <span className="w-6 h-6 rounded bg-primary/20 text-primary text-xs font-bold font-['Orbitron'] flex items-center justify-center">
                  {item.step}
                </span>
                {item.link ? (
                  <Link to={item.link} className="text-primary hover:underline font-medium">
                    {item.text}
                  </Link>
                ) : (
                  <span className="text-muted-foreground">{item.text}</span>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
})

// MCP Tools info component
const McpToolsInfo = memo(function McpToolsInfo() {
  const tools = [
    { name: 'list_challenges(token)', desc: '获取所有题目' },
    { name: 'start_challenge(token, challenge_id)', desc: '启动靶场，返回 HTTP 地址' },
    { name: 'submit_flag(token, challenge_id, flag)', desc: '提交 Flag' },
    { name: 'get_status(token)', desc: '获取当前状态' },
  ]

  return (
    <div className="cyber-card border-border/50 bg-muted/30 p-4">
      <div className="flex items-start gap-3">
        <Terminal className="h-5 w-5 text-muted-foreground mt-0.5 flex-shrink-0" />
        <div className="space-y-2">
          <p className="text-sm font-medium text-foreground font-['Exo_2']">Agent 可用的 MCP 工具</p>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
            {tools.map((tool) => (
              <div key={tool.name} className="flex items-center gap-2 text-xs">
                <code className="px-1.5 py-0.5 bg-primary/10 text-primary rounded font-['JetBrains_Mono'] text-[11px]">
                  {tool.name}
                </code>
                <span className="text-muted-foreground">- {tool.desc}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
})

export function ChallengeHall() {
  const [currentCategory, setCurrentCategory] = useState<string>('all')
  const [selectedImage, setSelectedImage] = useState<string>('')
  const [dismissedStatusId, setDismissedStatusId] = useState<string | null>(null)
  const [isLogsFullscreen, setIsLogsFullscreen] = useState(false)
  const [selectedChallenge, setSelectedChallenge] = useState<Challenge | null>(null)
  const [isDetailOpen, setIsDetailOpen] = useState(false)

  // Data queries
  const { data: challenges = [], isLoading: challengesLoading, refetch } = useChallenges()
  const { data: images = [], isLoading: imagesLoading } = useImages()
  const { data: agentStatus, refetch: refetchStatus } = useAgentStatus()
  const deployAgent = useDeployAgent()
  const stopAgent = useStopAgent()

  // Handle challenge card click
  const handleChallengeClick = useCallback((challenge: Challenge) => {
    setSelectedChallenge(challenge)
    setIsDetailOpen(true)
  }, [])

  // Filter challenges
  const filteredChallenges = useMemo(() => {
    if (currentCategory === 'all') return challenges
    return challenges.filter((c: Challenge) => c.category === currentCategory)
  }, [challenges, currentCategory])

  // Stats - derived values computed during render
  const totalChallenges = challenges.length
  const solvedCount = useMemo(
    () => challenges.filter((c: Challenge) => c.solved).length,
    [challenges]
  )
  const totalScore = useMemo(
    () => challenges
      .filter((c: Challenge) => c.solved)
      .reduce((sum: number, c: Challenge) => sum + c.score, 0),
    [challenges]
  )

  // 启动 Agent
  const handleDeployAgent = useCallback(async () => {
    if (!selectedImage) {
      toast.error('请先选择一个 Agent 镜像')
      return
    }

    setDismissedStatusId(null)

    try {
      const result = await deployAgent.mutateAsync({ agent_image: selectedImage })
      toast.success(result.message)
      refetchStatus()
    } catch (error) {
      toast.error('部署失败: ' + (error as Error).message)
    }
  }, [selectedImage, deployAgent, refetchStatus])

  // 停止 Agent
  const handleStopAgent = useCallback(async () => {
    try {
      await stopAgent.mutateAsync()
      toast.success('Agent 已停止')
      refetchStatus()
    } catch (error) {
      toast.error('停止失败: ' + (error as Error).message)
    }
  }, [stopAgent, refetchStatus])

  // 处理完成
  const handleCompleted = useCallback(() => {
    refetch()
    refetchStatus()
  }, [refetch, refetchStatus])

  // 关闭退出状态显示
  const handleDismissStatus = useCallback(() => {
    if (agentStatus?.run_id) {
      setDismissedStatusId(agentStatus.run_id)
    }
  }, [agentStatus?.run_id])

  const isAgentRunning = agentStatus?.running === true
  const showStatus = agentStatus && agentStatus.run_id && agentStatus.run_id !== dismissedStatusId
  const isExited = agentStatus?.status === 'exited'

  return (
    <div className="space-y-6">
      {/* Info banner */}
      <InfoBanner />

      {/* Agent Deploy Section */}
      <div className="fade-in-up relative" style={{ animationDelay: '0.1s' }}>
        <Card className={cn(
          'cyber-card border-2 transition-all duration-300 relative',
          isAgentRunning 
            ? 'border-emerald-500/50 bg-emerald-500/5' 
            : 'border-primary/30 bg-primary/5'
        )}>
          <CardHeader className="pb-4">
            <div className="flex items-center gap-3">
              <div className={cn(
                'w-10 h-10 rounded-lg flex items-center justify-center',
                isAgentRunning ? 'bg-emerald-500/20' : 'bg-primary/20'
              )}>
                <Bot className={cn(
                  'h-5 w-5',
                  isAgentRunning ? 'text-emerald-400' : 'text-primary'
                )} />
              </div>
              <div>
                <CardTitle className="text-lg font-['Exo_2']">部署 Agent</CardTitle>
                <CardDescription className="text-xs font-['JetBrains_Mono']">
                  SELECT_IMAGE_AND_DEPLOY
                </CardDescription>
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-4 relative">
              <div className="flex-1">
                <Select value={selectedImage} onValueChange={setSelectedImage} disabled={isAgentRunning}>
                  <SelectTrigger className="h-11">
                    <SelectValue placeholder={imagesLoading ? '加载中...' : '选择 Agent 镜像'} />
                  </SelectTrigger>
                  <SelectContent>
                    {images.length === 0 ? (
                      <SelectItem value="_none" disabled>
                        暂无镜像，请先上传
                      </SelectItem>
                    ) : (
                      images.map((image) => (
                        <SelectItem key={image} value={image}>
                          <div className="flex items-center gap-2">
                            <Box className="h-4 w-4 text-primary" />
                            <span className="font-['JetBrains_Mono'] text-sm">{image}</span>
                          </div>
                        </SelectItem>
                      ))
                    )}
                  </SelectContent>
                </Select>
              </div>
              {!isAgentRunning ? (
                <Button 
                  onClick={handleDeployAgent} 
                  disabled={!selectedImage || deployAgent.isPending || images.length === 0}
                  className="h-11 px-6 cyber-btn bg-primary hover:bg-primary/90 text-primary-foreground font-['Orbitron'] text-sm tracking-wider"
                  size="lg"
                >
                  <Play className="h-4 w-4 mr-2" />
                  {deployAgent.isPending ? '部署中...' : '部署 AGENT'}
                </Button>
              ) : (
                <Button 
                  variant="destructive" 
                  onClick={handleStopAgent}
                  disabled={stopAgent.isPending}
                  className="h-11 px-6 cyber-btn font-['Orbitron'] text-sm tracking-wider"
                  size="lg"
                >
                  <Square className="h-4 w-4 mr-2" />
                  {stopAgent.isPending ? '停止中...' : '停止 AGENT'}
                </Button>
              )}
            </div>

            {images.length === 0 && !imagesLoading && (
              <div className="flex items-center gap-3 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30">
                <AlertCircle className="h-4 w-4 text-amber-400" />
                <p className="text-sm text-amber-400">
                  您还没有上传任何 Agent 镜像。请前往{' '}
                  <Link to="/agents" className="text-primary hover:underline font-medium">
                    Agent & Token
                  </Link>{' '}
                  页面上传镜像。
                </p>
              </div>
            )}

            {/* Agent Running Status */}
            {showStatus && isAgentRunning && (
              <div className="flex items-center gap-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
                <div className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 pulse-dot" />
                  <span className="text-sm font-medium text-emerald-400 font-['Exo_2']">Agent 运行中</span>
                </div>
                <div className="text-sm text-muted-foreground font-['JetBrains_Mono']">
                  镜像: <code className="px-1.5 py-0.5 bg-muted rounded text-xs">{agentStatus.image}</code>
                </div>
                <div className="text-sm text-muted-foreground">
                  启动时间: {agentStatus.started_at ? new Date(agentStatus.started_at).toLocaleString() : 'N/A'}
                </div>
              </div>
            )}

            {/* Agent Exited Status */}
            {showStatus && isExited && (
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg bg-red-500/10 border border-red-500/30">
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-red-400" />
                      <span className="text-sm font-medium text-red-600">
                        Agent 已退出 (退出码: {agentStatus.exit_code ?? 'N/A'})
                      </span>
                    </div>
                    <div className="text-sm text-muted-foreground font-['JetBrains_Mono']">
                      镜像: <code className="px-1.5 py-0.5 bg-muted rounded text-xs">{agentStatus.image}</code>
                    </div>
                  </div>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="h-6 w-6 text-muted-foreground hover:text-foreground"
                    onClick={handleDismissStatus}
                    title="关闭"
                  >
                    <X className="h-4 w-4" />
                  </Button>
                </div>
                
                {agentStatus.error && (
                  <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/30">
                    <p className="text-sm font-medium text-red-600 mb-1">错误信息:</p>
                    <code className="text-xs text-red-400 font-['JetBrains_Mono']">{agentStatus.error}</code>
                  </div>
                )}
                
                {agentStatus.logs_tail && (
                  <>
                    {/* 普通模式 */}
                    {!isLogsFullscreen && (
                      <div className="rounded-lg bg-muted/50 border border-border">
                        <div className="flex items-center justify-between px-3 pt-3 pb-2 relative z-10">
                          <p className="text-sm font-medium text-muted-foreground">最后日志:</p>
                          <Button
                            type="button"
                            variant="ghost"
                            size="icon"
                            className="h-6 w-6 text-muted-foreground hover:text-primary hover:bg-primary/10"
                            onClick={() => setIsLogsFullscreen(true)}
                            title="全屏显示"
                          >
                            <Maximize2 className="h-4 w-4" />
                          </Button>
                        </div>
                        <div className="logs-scroll-container">
                          <pre className="logs-content">
{agentStatus.logs_tail}
                          </pre>
                        </div>
                      </div>
                    )}

                    {/* 全屏模式 - 使用 Portal 渲染到 body */}
                    {isLogsFullscreen && createPortal(
                      <div className="fixed inset-0 z-[9999] bg-[#0a0a0f] flex flex-col">
                        <div className="flex items-center justify-between px-6 py-4 bg-[#1a1b26] border-b border-[#2a2b36]">
                          <div className="flex items-center gap-3">
                            <Terminal className="h-5 w-5 text-primary" />
                            <h3 className="text-lg font-semibold font-['Exo_2'] text-white">Agent 运行日志</h3>
                            <span className="text-xs text-muted-foreground font-['JetBrains_Mono']">
                              退出码: {agentStatus.exit_code ?? 'N/A'}
                            </span>
                          </div>
                          <button
                            type="button"
                            className="flex items-center justify-center h-8 w-8 rounded-md text-gray-400 hover:text-primary hover:bg-primary/10 transition-colors"
                            onClick={() => setIsLogsFullscreen(false)}
                            title="退出全屏"
                          >
                            <Minimize2 className="h-5 w-5" />
                          </button>
                        </div>
                        <div className="flex-1 overflow-auto p-6">
                          <pre className="logs-content">
{agentStatus.logs_tail}
                          </pre>
                        </div>
                      </div>,
                      document.body
                    )}
                  </>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Agent Terminal */}
      {showStatus && isAgentRunning && agentStatus?.run_id && (
        <div style={{ animationDelay: '0.2s' }}>
          <div className="rounded-lg border border-primary/20 bg-card shadow-sm">
            <div className="flex items-center gap-2 px-6 py-4 border-b border-border/50">
              <Terminal className="h-4 w-4 text-primary" />
              <h3 className="text-base font-semibold font-['Exo_2']">Agent 运行日志</h3>
            </div>
            <div style={{ height: '400px' }}>
              <AgentTerminal 
                runId={agentStatus.run_id} 
                onCompleted={handleCompleted}
              />
            </div>
          </div>
        </div>
      )}

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <StatCard 
          label="Total Challenges" 
          value={totalChallenges} 
          icon={Target}
        />
        <StatCard 
          label="Solved" 
          value={solvedCount} 
          subValue={`/ ${totalChallenges}`}
          icon={CheckCircle}
          variant="success"
        />
        <StatCard 
          label="Current Score" 
          value={totalScore} 
          icon={Zap}
          variant="primary"
        />
      </div>

      {/* Category Tabs and Refresh */}
      <div className="flex items-center justify-between gap-4">
        <Tabs value={currentCategory} onValueChange={setCurrentCategory}>
          <TabsList className="bg-muted/50 p-1">
            {CATEGORIES.map((cat) => (
              <TabsTrigger 
                key={cat} 
                value={cat} 
                className="font-['Exo_2'] text-xs uppercase tracking-wider data-[state=active]:bg-primary/20 data-[state=active]:text-primary"
              >
                {cat === 'all' ? '全部' : cat}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={() => refetch()} 
          disabled={challengesLoading}
          className="border-border/50 hover:border-primary/50 font-['Exo_2']"
        >
          <RefreshCw className={cn('h-4 w-4 mr-2', challengesLoading && 'animate-spin')} />
          刷新
        </Button>
      </div>

      {/* Challenge Grid */}
      {challengesLoading ? (
        <div className="text-center py-16 text-muted-foreground">
          <div className="w-8 h-8 border-2 border-primary/30 border-t-primary rounded-full animate-spin mx-auto mb-4" />
          <p className="font-['JetBrains_Mono'] text-sm">LOADING_CHALLENGES...</p>
        </div>
      ) : filteredChallenges.length === 0 ? (
        <div className="text-center py-16 text-muted-foreground">
          <Target className="h-12 w-12 mx-auto mb-4 opacity-30" />
          <p className="font-['Exo_2']">暂无题目</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {filteredChallenges.map((challenge: Challenge) => (
            <ChallengeCard 
              key={challenge.id} 
              challenge={challenge}
              onClick={() => handleChallengeClick(challenge)}
            />
          ))}
        </div>
      )}

      {/* MCP Tools Info */}
      <McpToolsInfo />

      {/* Challenge Detail Modal */}
      <Dialog open={isDetailOpen} onOpenChange={setIsDetailOpen}>
        <DialogContent className="cyber-card max-w-lg">
          <DialogHeader>
            <DialogTitle className="font-['Exo_2'] text-lg">
              {selectedChallenge?.name}
            </DialogTitle>
            <DialogDescription className="font-['JetBrains_Mono'] text-xs">
              CHALLENGE_DETAILS
            </DialogDescription>
          </DialogHeader>
          {selectedChallenge && (
            <ChallengeDetailModal
              challengeId={selectedChallenge.id}
              challenge={selectedChallenge}
            />
          )}
        </DialogContent>
      </Dialog>
    </div>
  )
}
