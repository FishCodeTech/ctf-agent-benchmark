import { useState } from 'react'
import { RefreshCw, Plus, Play, Pause, Clock, Timer, CheckCircle } from 'lucide-react'
import { toast } from 'sonner'

import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import {
  useAdminCompetitions,
  useCreateCompetition,
  useActivateCompetition,
  useDeactivateCompetition,
  useExtendCompetition,
  usePauseCompetition,
  useResumeCompetition,
  Competition,
} from '@/services/adminQueries'
import { cn } from '@/lib/utils'

const statusLabels: Record<string, string> = {
  draft: '草稿',
  upcoming: '即将开始',
  running: '进行中',
  paused: '已暂停',
  ended: '已结束',
  archived: '已归档',
}

const statusColors: Record<string, string> = {
  draft: 'bg-gray-500',
  upcoming: 'bg-blue-500',
  running: 'bg-green-500',
  paused: 'bg-yellow-500',
  ended: 'bg-red-500',
  archived: 'bg-gray-400',
}

function formatDuration(seconds: number): string {
  const hours = Math.floor(seconds / 3600)
  const minutes = Math.floor((seconds % 3600) / 60)
  const secs = seconds % 60
  
  if (hours > 0) {
    return `${hours}h ${minutes}m ${secs}s`
  }
  if (minutes > 0) {
    return `${minutes}m ${secs}s`
  }
  return `${secs}s`
}

export function AdminCompetition() {
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [newCompetition, setNewCompetition] = useState({
    name: '',
    description: '',
    start_time: '',
    end_time: '',
    freeze_time: '',
  })

  const { data: competitions, isLoading, refetch } = useAdminCompetitions()
  const createCompetition = useCreateCompetition()
  const activateCompetition = useActivateCompetition()
  const deactivateCompetition = useDeactivateCompetition()
  const extendCompetition = useExtendCompetition()
  const pauseCompetition = usePauseCompetition()
  const resumeCompetition = useResumeCompetition()

  const handleCreate = async () => {
    if (!newCompetition.name || !newCompetition.start_time || !newCompetition.end_time) {
      toast.error('请填写必填字段')
      return
    }

    try {
      await createCompetition.mutateAsync({
        name: newCompetition.name,
        description: newCompetition.description || undefined,
        start_time: new Date(newCompetition.start_time).toISOString(),
        end_time: new Date(newCompetition.end_time).toISOString(),
        freeze_time: newCompetition.freeze_time
          ? new Date(newCompetition.freeze_time).toISOString()
          : undefined,
      })
      toast.success('比赛已创建')
      setShowCreateDialog(false)
      setNewCompetition({ name: '', description: '', start_time: '', end_time: '', freeze_time: '' })
    } catch (error) {
      toast.error('创建失败: ' + (error as Error).message)
    }
  }

  const handleActivate = async (id: string) => {
    try {
      await activateCompetition.mutateAsync(id)
      toast.success('比赛已激活')
    } catch (error) {
      toast.error('激活失败: ' + (error as Error).message)
    }
  }

  const handleDeactivate = async (id: string) => {
    try {
      await deactivateCompetition.mutateAsync(id)
      toast.success('比赛已停用')
    } catch (error) {
      toast.error('停用失败: ' + (error as Error).message)
    }
  }


  const handlePause = async (id: string) => {
    try {
      await pauseCompetition.mutateAsync(id)
      toast.success('比赛已暂停')
    } catch (error) {
      toast.error('暂停失败: ' + (error as Error).message)
    }
  }

  const handleResume = async (id: string) => {
    try {
      await resumeCompetition.mutateAsync(id)
      toast.success('比赛已恢复')
    } catch (error) {
      toast.error('恢复失败: ' + (error as Error).message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">比赛管理</h1>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isLoading}>
            <RefreshCw className={isLoading ? 'h-4 w-4 mr-2 animate-spin' : 'h-4 w-4 mr-2'} />
            刷新
          </Button>
          <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus className="h-4 w-4 mr-2" />
                创建比赛
              </Button>
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>创建新比赛</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <div className="space-y-2">
                  <Label>比赛名称 *</Label>
                  <Input
                    value={newCompetition.name}
                    onChange={(e) => setNewCompetition({ ...newCompetition, name: e.target.value })}
                    placeholder="CTF 2026"
                  />
                </div>
                <div className="space-y-2">
                  <Label>描述</Label>
                  <Input
                    value={newCompetition.description}
                    onChange={(e) =>
                      setNewCompetition({ ...newCompetition, description: e.target.value })
                    }
                    placeholder="年度安全挑战赛"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>开始时间 *</Label>
                    <Input
                      type="datetime-local"
                      value={newCompetition.start_time}
                      onChange={(e) =>
                        setNewCompetition({ ...newCompetition, start_time: e.target.value })
                      }
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>结束时间 *</Label>
                    <Input
                      type="datetime-local"
                      value={newCompetition.end_time}
                      onChange={(e) =>
                        setNewCompetition({ ...newCompetition, end_time: e.target.value })
                      }
                    />
                  </div>
                </div>
                <div className="space-y-2">
                  <Label>榜单冻结时间</Label>
                  <Input
                    type="datetime-local"
                    value={newCompetition.freeze_time}
                    onChange={(e) =>
                      setNewCompetition({ ...newCompetition, freeze_time: e.target.value })
                    }
                  />
                </div>
                <Button onClick={handleCreate} disabled={createCompetition.isPending} className="w-full">
                  {createCompetition.isPending ? '创建中...' : '创建比赛'}
                </Button>
              </div>
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Competition List */}
      {isLoading ? (
        <div className="text-center py-8 text-muted-foreground">加载中...</div>
      ) : competitions?.length === 0 ? (
        <Card>
          <CardContent className="text-center py-8 text-muted-foreground">
            暂无比赛，点击上方按钮创建
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {competitions?.map((comp) => (
            <CompetitionCard
              key={comp.id}
              competition={comp}
              onActivate={() => handleActivate(comp.id)}
              onDeactivate={() => handleDeactivate(comp.id)}
              onPause={() => handlePause(comp.id)}
              onResume={() => handleResume(comp.id)}
              onExtend={async (minutes) => {
                await extendCompetition.mutateAsync({ id: comp.id, minutes })
              }}
            />
          ))}
        </div>
      )}
    </div>
  )
}

function CompetitionCard({
  competition,
  onActivate,
  onDeactivate,
  onPause,
  onResume,
  onExtend,
}: {
  competition: Competition
  onActivate: () => void
  onDeactivate: () => void
  onPause: () => void
  onResume: () => void
  onExtend: (minutes: number) => Promise<void>
}) {
  const [extendMinutes, setExtendMinutes] = useState('')
  const [extending, setExtending] = useState(false)

  const handleExtend = async () => {
    const minutes = parseInt(extendMinutes)
    if (!minutes || minutes <= 0) return

    setExtending(true)
    try {
      await onExtend(minutes)
      setExtendMinutes('')
      toast.success(`比赛已延长 ${minutes} 分钟`)
    } catch (error) {
      toast.error('延长失败')
    } finally {
      setExtending(false)
    }
  }

  return (
    <Card className={cn(competition.is_active && 'border-primary')}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <CardTitle>{competition.name}</CardTitle>
            <Badge className={cn('text-white', statusColors[competition.computed_status])}>
              {statusLabels[competition.computed_status] || competition.computed_status}
            </Badge>
            {competition.is_active && (
              <Badge variant="outline" className="border-primary text-primary">
                当前激活
              </Badge>
            )}
            {competition.is_frozen && (
              <Badge variant="secondary">榜单已冻结</Badge>
            )}
          </div>
          <div className="flex items-center gap-2">
            {competition.computed_status === 'running' && (
              <Button variant="outline" size="sm" onClick={onPause}>
                <Pause className="h-4 w-4 mr-1" />
                暂停
              </Button>
            )}
            {competition.computed_status === 'paused' && (
              <Button variant="outline" size="sm" onClick={onResume}>
                <Play className="h-4 w-4 mr-1" />
                恢复
              </Button>
            )}
            {competition.is_active ? (
              <Button variant="destructive" size="sm" onClick={onDeactivate}>
                停用
              </Button>
            ) : (
              <Button size="sm" onClick={onActivate}>
                <CheckCircle className="h-4 w-4 mr-1" />
                激活
              </Button>
            )}
          </div>
        </div>
        {competition.description && (
          <CardDescription>{competition.description}</CardDescription>
        )}
      </CardHeader>
      <CardContent>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div>
            <div className="text-sm text-muted-foreground">开始时间</div>
            <div className="font-medium">
              {new Date(competition.start_time).toLocaleString('zh-CN')}
            </div>
          </div>
          <div>
            <div className="text-sm text-muted-foreground">结束时间</div>
            <div className="font-medium">
              {new Date(competition.end_time).toLocaleString('zh-CN')}
            </div>
          </div>
          {competition.freeze_time && (
            <div>
              <div className="text-sm text-muted-foreground">冻结时间</div>
              <div className="font-medium">
                {new Date(competition.freeze_time).toLocaleString('zh-CN')}
              </div>
            </div>
          )}
          {competition.time_remaining !== null && (
            <div>
              <div className="text-sm text-muted-foreground">剩余时间</div>
              <div className="font-medium text-primary">
                <Timer className="h-4 w-4 inline mr-1" />
                {formatDuration(competition.time_remaining)}
              </div>
            </div>
          )}
          {competition.time_until_start !== null && (
            <div>
              <div className="text-sm text-muted-foreground">距离开始</div>
              <div className="font-medium text-blue-500">
                <Clock className="h-4 w-4 inline mr-1" />
                {formatDuration(competition.time_until_start)}
              </div>
            </div>
          )}
        </div>

        {/* Extend time controls (only for running competitions) */}
        {(competition.computed_status === 'running' || competition.computed_status === 'paused') && (
          <div className="mt-4 pt-4 border-t flex items-center gap-2">
            <Input
              type="number"
              placeholder="延长分钟数"
              value={extendMinutes}
              onChange={(e) => setExtendMinutes(e.target.value)}
              className="w-32"
            />
            <Button
              variant="outline"
              size="sm"
              onClick={handleExtend}
              disabled={extending || !extendMinutes}
            >
              {extending ? '延长中...' : '延长比赛'}
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
