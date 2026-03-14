import { useState, useCallback, useMemo, memo } from 'react'
import { toast } from 'sonner'
import { 
  RefreshCw, Trash2, Copy, Box, Key, Eye, EyeOff, RotateCcw, 
  Terminal, Upload, Shield, Cpu, Zap, Code
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { useImages, useApiToken, useResetApiToken } from '@/services/queries'
import { useAuthStore } from '@/stores/authStore'
import { api } from '@/services/api'
import { cn } from '@/lib/utils'

// Step item component
const StepItem = memo(function StepItem({ 
  number, 
  title, 
  command, 
  onCopy 
}: { 
  number: string
  title: string
  command: string
  onCopy: () => void
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center gap-2">
        <span className="w-6 h-6 rounded bg-primary/20 text-primary text-xs font-bold font-['Orbitron'] flex items-center justify-center">
          {number}
        </span>
        <span className="text-sm font-medium font-['Exo_2']">{title}</span>
      </div>
      <div className="flex items-center gap-2">
        <code className="flex-1 p-3 bg-muted/50 border border-border/50 rounded-lg text-sm font-['JetBrains_Mono'] text-muted-foreground overflow-x-auto">
          {command}
        </code>
        <Button
          variant="ghost"
          size="icon"
          onClick={onCopy}
          className="flex-shrink-0 h-10 w-10 hover:bg-primary/10 hover:text-primary"
        >
          <Copy className="h-4 w-4" />
        </Button>
      </div>
    </div>
  )
})

// Image item component
const ImageItem = memo(function ImageItem({ 
  image, 
  onDelete, 
  isDeleting 
}: { 
  image: string
  onDelete: () => void
  isDeleting: boolean
}) {
  return (
    <div className="flex items-center justify-between p-4 rounded-lg border border-border/50 bg-muted/30 hover:border-primary/30 transition-all duration-200 group">
      <div className="flex items-center gap-3">
        <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center group-hover:bg-primary/20 transition-colors">
          <Box className="h-5 w-5 text-primary" />
        </div>
        <code className="font-['JetBrains_Mono'] text-sm text-foreground">{image}</code>
      </div>
      <Button
        variant="ghost"
        size="icon"
        onClick={onDelete}
        disabled={isDeleting}
        className="h-9 w-9 text-muted-foreground hover:text-destructive hover:bg-destructive/10"
      >
        {isDeleting ? (
          <RefreshCw className="h-4 w-4 animate-spin" />
        ) : (
          <Trash2 className="h-4 w-4" />
        )}
      </Button>
    </div>
  )
})

// Development guide component
const AgentDevelopmentGuide = memo(function AgentDevelopmentGuide() {
  return (
    <div className="space-y-4 p-4 bg-muted/30 rounded-lg border border-border/50">
      <div className="flex items-center gap-2">
        <Code className="h-5 w-5 text-primary" />
        <span className="text-sm font-medium font-['Exo_2']">Agent 开发指南 (使用 standard MCP 协议)</span>
      </div>
      
      <div className="space-y-4 text-sm">
        <div>
          <p className="text-muted-foreground font-medium mb-2">MCP 服务端点:</p>
          <div className="space-y-1 ml-4">
            <p className="text-muted-foreground">
              SSE (推荐): <code className="px-1.5 py-0.5 bg-primary/10 text-primary rounded font-['JetBrains_Mono'] text-xs">http://platform:8000/mcp</code>
            </p>
            <p className="text-muted-foreground">
              外部调试: <code className="px-1.5 py-0.5 bg-primary/10 text-primary rounded font-['JetBrains_Mono'] text-xs">http://localhost:8000/mcp</code>
            </p>
          </div>
        </div>
        
        <div>
          <p className="text-muted-foreground font-medium mb-2">使用官方 MCP Python SDK:</p>
          <pre className="p-3 bg-[#0d0d12] border border-border/50 rounded-lg text-xs font-['JetBrains_Mono'] text-gray-300 overflow-x-auto">
{`from mcp import ClientSession
from mcp.client.sse import sse_client

async with sse_client("http://platform:8000/mcp") as streams:
    async with ClientSession(*streams) as session:
        await session.initialize()
        
        # 列出工具
        tools = await session.list_tools()
        
        # 调用工具
        result = await session.call_tool(
            "list_challenges",
            {"token": "your_token"}
        )`}
          </pre>
        </div>
        
        <div>
          <p className="text-muted-foreground font-medium mb-2">解题流程:</p>
          <ol className="list-decimal list-inside space-y-1 ml-4 text-muted-foreground">
            <li>调用 <code className="px-1 py-0.5 bg-muted rounded text-xs font-['JetBrains_Mono']">list_challenges(token)</code> 获取题目列表</li>
            <li>调用 <code className="px-1 py-0.5 bg-muted rounded text-xs font-['JetBrains_Mono']">start_challenge(token, challenge_id)</code> 启动靶场</li>
            <li>通过返回的 target_url 用 HTTP 与靶场交互</li>
            <li>调用 <code className="px-1 py-0.5 bg-muted rounded text-xs font-['JetBrains_Mono']">submit_flag(token, challenge_id, flag)</code> 提交答案</li>
            <li>调用 <code className="px-1 py-0.5 bg-muted rounded text-xs font-['JetBrains_Mono']">stop_challenge(token, challenge_id)</code> 停止靶场</li>
          </ol>
        </div>
      </div>
    </div>
  )
})

export function AgentManager() {
  const { team } = useAuthStore()
  const { data: images = [], refetch, isLoading } = useImages()
  const { data: tokenData, isLoading: tokenLoading } = useApiToken()
  const resetToken = useResetApiToken()
  const [deleting, setDeleting] = useState<string | null>(null)
  const [showToken, setShowToken] = useState(false)

  const handleDelete = useCallback(async (image: string) => {
    const [repo, tag] = image.split(':')
    setDeleting(image)

    try {
      await api.delete(`/images/${repo}/${tag}`)
      toast.success('镜像删除成功')
      refetch()
    } catch {
      toast.error('删除失败')
    } finally {
      setDeleting(null)
    }
  }, [refetch])

  const copyCommand = useCallback((text: string) => {
    navigator.clipboard.writeText(text)
    toast.success('已复制到剪贴板')
  }, [])

  const handleResetToken = useCallback(async () => {
    if (!confirm('确定要重置 API Token 吗？\n\n重置后，使用旧 Token 的 Agent 将无法连接平台。')) {
      return
    }
    try {
      await resetToken.mutateAsync()
      toast.success('API Token 已重置')
    } catch {
      toast.error('重置失败')
    }
  }, [resetToken])

  const registryHost = useMemo(() => window.location.hostname, [])
  const project = useMemo(
    () => team?.harbor_project || team?.name?.toLowerCase().replace(/\s+/g, '-') || 'your-project',
    [team?.harbor_project, team?.name]
  )

  const buildCommand = `docker build -t ${registryHost}:5000/${project}/my-agent:v1 .`
  const pushCommand = `docker push ${registryHost}:5000/${project}/my-agent:v1`

  return (
    <div className="space-y-6 stagger-children">
      {/* API Token Section */}
      <Card className="cyber-card border-primary/30 bg-primary/5">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
              <Key className="h-5 w-5 text-primary" />
            </div>
            <div>
              <CardTitle className="text-lg font-['Exo_2']">API Token</CardTitle>
              <CardDescription className="text-xs font-['JetBrains_Mono']">
                MCP_AUTHENTICATION_KEY
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <div className="flex-1 relative">
              <code className="block w-full p-3 bg-muted/50 border border-border/50 rounded-lg text-sm font-['JetBrains_Mono'] pr-24 overflow-hidden">
                {tokenLoading ? (
                  <span className="text-muted-foreground">加载中...</span>
                ) : showToken ? (
                  <span className="text-primary">{tokenData?.api_token}</span>
                ) : (
                  <span className="text-muted-foreground">{'•'.repeat(64)}</span>
                )}
              </code>
              <div className="absolute right-2 top-1/2 -translate-y-1/2 flex gap-1">
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 hover:bg-primary/10 hover:text-primary"
                  onClick={() => setShowToken(prev => !prev)}
                  title={showToken ? '隐藏' : '显示'}
                >
                  {showToken ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </Button>
                <Button
                  variant="ghost"
                  size="icon"
                  className="h-8 w-8 hover:bg-primary/10 hover:text-primary"
                  onClick={() => tokenData?.api_token && copyCommand(tokenData.api_token)}
                  disabled={tokenLoading}
                  title="复制"
                >
                  <Copy className="h-4 w-4" />
                </Button>
              </div>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={handleResetToken}
              disabled={resetToken.isPending}
              className="border-border/50 hover:border-destructive/50 hover:bg-destructive/10 hover:text-destructive font-['Exo_2']"
            >
              {resetToken.isPending ? (
                <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
              ) : (
                <RotateCcw className="h-4 w-4 mr-2" />
              )}
              重置
            </Button>
          </div>

          {/* Usage info */}
          <div className="p-3 rounded-lg bg-blue-500/10 border border-blue-500/30">
            <div className="flex items-start gap-2">
              <Zap className="h-4 w-4 text-blue-400 mt-0.5 flex-shrink-0" />
              <p className="text-sm text-blue-400">
                <strong className="font-['Exo_2']">使用方式：</strong>
                <span className="font-['JetBrains_Mono'] text-xs ml-1">
                  在每个 MCP 工具调用中传入 <code className="px-1 py-0.5 bg-blue-500/20 rounded">token</code> 参数。
                  例如：<code className="px-1 py-0.5 bg-blue-500/20 rounded">list_challenges(token="your_token")</code>
                </span>
              </p>
            </div>
          </div>

          {/* Security warning */}
          <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30">
            <div className="flex items-start gap-2">
              <Shield className="h-4 w-4 text-amber-400 mt-0.5 flex-shrink-0" />
              <p className="text-sm text-amber-400">
                <strong className="font-['Exo_2']">安全提示：</strong>
                <span className="ml-1">
                  请妥善保管您的 Token，不要分享给他人。如果 Token 泄露，请立即点击"重置"生成新的 Token。
                </span>
              </p>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Push Instructions */}
      <Card className="cyber-card">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-secondary/20 flex items-center justify-center">
              <Upload className="h-5 w-5 text-secondary" />
            </div>
            <div>
              <CardTitle className="text-lg font-['Exo_2']">推送 Agent 镜像</CardTitle>
              <CardDescription className="text-xs font-['JetBrains_Mono']">
                DOCKER_IMAGE_PUSH_GUIDE
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <StepItem
            number="01"
            title="构建您的 Agent 镜像"
            command={buildCommand}
            onCopy={() => copyCommand(buildCommand)}
          />

          <StepItem
            number="02"
            title="推送镜像到平台"
            command={pushCommand}
            onCopy={() => copyCommand(pushCommand)}
          />

          <AgentDevelopmentGuide />
        </CardContent>
      </Card>

      {/* Image List */}
      <Card className="cyber-card">
        <CardHeader className="flex flex-row items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-muted flex items-center justify-center">
              <Cpu className="h-5 w-5 text-muted-foreground" />
            </div>
            <div>
              <CardTitle className="text-lg font-['Exo_2']">我的镜像</CardTitle>
              <CardDescription className="text-xs font-['JetBrains_Mono']">
                UPLOADED_AGENT_IMAGES
              </CardDescription>
            </div>
          </div>
          <Button 
            variant="outline" 
            size="icon" 
            onClick={() => refetch()} 
            disabled={isLoading}
            className="border-border/50 hover:border-primary/50"
          >
            <RefreshCw className={cn('h-4 w-4', isLoading && 'animate-spin')} />
          </Button>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="text-center py-12 text-muted-foreground">
              <div className="w-8 h-8 border-2 border-primary/30 border-t-primary rounded-full animate-spin mx-auto mb-4" />
              <p className="font-['JetBrains_Mono'] text-sm">LOADING_IMAGES...</p>
            </div>
          ) : images.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <Box className="h-12 w-12 mx-auto mb-4 opacity-30" />
              <p className="font-['Exo_2']">暂无镜像</p>
              <p className="text-sm text-muted-foreground/70 mt-1">按照上方步骤推送您的第一个 Agent 镜像</p>
            </div>
          ) : (
            <div className="space-y-2">
              {images.map((image) => (
                <ImageItem
                  key={image}
                  image={image}
                  onDelete={() => handleDelete(image)}
                  isDeleting={deleting === image}
                />
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
