import { useState } from 'react'
import { RefreshCw, Save, Settings, Box, Globe, Bug } from 'lucide-react'
import { toast } from 'sonner'

import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsList, TabsTrigger, TabsContent } from '@/components/ui/tabs'
import { useAdminConfigs, useUpdateConfig, SystemConfig } from '@/services/adminQueries'
import { cn } from '@/lib/utils'

const categoryIcons: Record<string, any> = {
  docker: Box,
  platform: Settings,
  network: Globe,
  debug: Bug,
}

const categoryLabels: Record<string, string> = {
  docker: 'Docker 配置',
  platform: '平台配置',
  network: '网络配置',
  debug: '调试模式',
}

// Detailed field descriptions for better UX
const fieldDescriptions: Record<string, Record<string, string>> = {
  'platform.limits': {
    max_concurrent_agents: '每个队伍同时运行的 Agent 容器数量上限。设为 1 表示队伍同一时间只能运行 1 个 Agent，防止资源抢占。',
    max_concurrent_targets: '每个队伍同时运行的靶场容器数量上限。限制单个 Agent 最多同时启动的题目靶场数量，控制资源消耗。',
  },
  'platform.name': {
    name: '平台显示名称，将展示在登录页面和页面顶部导航栏。',
    logo: '平台 Logo 图片 URL，留空则使用默认图标。建议使用正方形透明背景 PNG 图片。',
  },
  'platform.registration': {
    enabled: '是否开放用户注册。关闭后新用户将无法注册账号。',
    require_approval: '是否需要管理员审核。开启后新注册用户需要管理员批准才能登录。',
  },
  'platform.flag_format': {
    pattern: 'Flag 格式验证正则表达式。提交的 Flag 必须匹配此格式才能被接受。',
  },
  'docker.host': {
    url: 'Docker 守护进程连接地址。通常为 unix:///var/run/docker.sock 或 tcp://host:port',
  },
  'docker.registry': {
    url: 'Docker Registry 地址，用于存储和拉取 Agent 镜像。',
    username: 'Registry 用户名（如需认证）',
    password: 'Registry 密码（如需认证）',
  },
  'docker.resources.default': {
    cpu_limit: '容器 CPU 核心数限制',
    memory_limit: '容器内存限制，支持单位: g (GB), m (MB)',
    timeout_minutes: 'Agent 运行超时时间（分钟），超时后自动停止',
  },
  'docker.sidecar_image': {
    image: 'Sidecar 容器镜像，用于收集 Agent 日志和通信',
  },
  'network.external_url': {
    url: '平台外部访问 URL，用于生成调试模式下的靶场访问链接',
  },
  'network.mcp_endpoint': {
    internal: 'MCP 内部端点，容器内部访问使用',
    external: 'MCP 外部端点，Agent 连接使用',
  },
  'debug.global_enabled': {
    enabled: '全局调试模式开关。开启后所有用户都可以使用调试功能',
  },
}

export function AdminConfig() {
  const [currentCategory, setCurrentCategory] = useState('docker')
  const { data, isLoading, refetch } = useAdminConfigs()
  const updateConfig = useUpdateConfig()

  const configsByCategory = data?.configs.reduce(
    (acc, config) => {
      if (!acc[config.category]) acc[config.category] = []
      acc[config.category].push(config)
      return acc
    },
    {} as Record<string, SystemConfig[]>
  ) || {}

  const categories = Object.keys(configsByCategory)

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">系统配置</h1>
        <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isLoading}>
          <RefreshCw className={isLoading ? 'h-4 w-4 mr-2 animate-spin' : 'h-4 w-4 mr-2'} />
          刷新
        </Button>
      </div>

      {isLoading ? (
        <div className="text-center py-8 text-muted-foreground">加载中...</div>
      ) : (
        <Tabs value={currentCategory} onValueChange={setCurrentCategory}>
          <TabsList>
            {categories.map((cat) => {
              const Icon = categoryIcons[cat] || Settings
              return (
                <TabsTrigger key={cat} value={cat} className="gap-2">
                  <Icon className="h-4 w-4" />
                  {categoryLabels[cat] || cat}
                </TabsTrigger>
              )
            })}
          </TabsList>

          {categories.map((cat) => (
            <TabsContent key={cat} value={cat} className="space-y-4 mt-4">
              {configsByCategory[cat]?.map((config) => (
                <ConfigCard key={config.key} config={config} onUpdate={updateConfig.mutateAsync} />
              ))}
            </TabsContent>
          ))}
        </Tabs>
      )}
    </div>
  )
}

function ConfigCard({
  config,
  onUpdate,
}: {
  config: SystemConfig
  onUpdate: (params: { key: string; value: Record<string, any> }) => Promise<SystemConfig>
}) {
  const [editedValue, setEditedValue] = useState(config.value)
  const [saving, setSaving] = useState(false)
  const [hasChanges, setHasChanges] = useState(false)

  const handleFieldChange = (fieldKey: string, fieldValue: any) => {
    const newValue = { ...editedValue, [fieldKey]: fieldValue }
    setEditedValue(newValue)
    setHasChanges(JSON.stringify(newValue) !== JSON.stringify(config.value))
  }

  const handleSave = async () => {
    setSaving(true)
    try {
      await onUpdate({ key: config.key, value: editedValue })
      setHasChanges(false)
      toast.success('配置已保存')
    } catch (error) {
      toast.error('保存失败: ' + (error as Error).message)
    } finally {
      setSaving(false)
    }
  }

  const handleReset = () => {
    setEditedValue(config.value)
    setHasChanges(false)
  }

  return (
    <Card className={cn(hasChanges && 'border-primary')}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="text-base">{config.key}</CardTitle>
            {config.description && (
              <CardDescription>{config.description}</CardDescription>
            )}
          </div>
          {hasChanges && (
            <div className="flex gap-2">
              <Button variant="outline" size="sm" onClick={handleReset}>
                取消
              </Button>
              <Button size="sm" onClick={handleSave} disabled={saving}>
                <Save className="h-4 w-4 mr-1" />
                {saving ? '保存中...' : '保存'}
              </Button>
            </div>
          )}
        </div>
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {Object.entries(editedValue).map(([fieldKey, fieldValue]) => {
            const fieldDesc = fieldDescriptions[config.key]?.[fieldKey]
            return (
              <div key={fieldKey} className="space-y-2">
                <Label className="flex items-center gap-1">
                  {fieldKey}
                </Label>
                {fieldDesc && (
                  <p className="text-xs text-muted-foreground leading-relaxed">
                    {fieldDesc}
                  </p>
                )}
                {typeof fieldValue === 'boolean' ? (
                  <div className="flex items-center gap-2">
                    <input
                      type="checkbox"
                      checked={fieldValue}
                      onChange={(e) => handleFieldChange(fieldKey, e.target.checked)}
                      className="h-4 w-4"
                    />
                    <span className="text-sm text-muted-foreground">
                      {fieldValue ? '已启用' : '已禁用'}
                    </span>
                  </div>
                ) : typeof fieldValue === 'number' ? (
                  <Input
                    type="number"
                    value={fieldValue}
                    onChange={(e) => handleFieldChange(fieldKey, parseInt(e.target.value) || 0)}
                  />
                ) : (
                  <Input
                    value={fieldValue as string}
                    onChange={(e) => handleFieldChange(fieldKey, e.target.value)}
                  />
                )}
              </div>
            )
          })}
        </div>
      </CardContent>
    </Card>
  )
}
