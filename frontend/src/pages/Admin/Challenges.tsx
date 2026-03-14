import { useState } from 'react'
import { RefreshCw, Plus, Edit, Trash2, Eye, EyeOff, Bug } from 'lucide-react'
import { toast } from 'sonner'

import { Card, CardContent } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Badge } from '@/components/ui/badge'
import { Tabs, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from '@/components/ui/dialog'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import {
  useAdminChallenges,
  useCreateChallenge,
  useUpdateChallenge,
  useDeleteChallenge,
  AdminChallenge,
} from '@/services/adminQueries'
import { cn } from '@/lib/utils'

const CATEGORIES = ['all', 'web', 'pwn', 'reverse', 'misc', 'crypto'] as const

const categoryColors: Record<string, string> = {
  web: 'bg-blue-500',
  pwn: 'bg-red-500',
  reverse: 'bg-purple-500',
  misc: 'bg-green-500',
  crypto: 'bg-yellow-500',
}

const difficultyLabels: Record<string, string> = {
  easy: '简单',
  medium: '中等',
  hard: '困难',
  insane: '地狱',
}

const difficultyColors: Record<string, string> = {
  easy: 'text-green-500',
  medium: 'text-yellow-500',
  hard: 'text-orange-500',
  insane: 'text-red-500',
}

const statusLabels: Record<string, string> = {
  draft: '草稿',
  published: '已发布',
  hidden: '已隐藏',
}

export function AdminChallenges() {
  const [currentCategory, setCurrentCategory] = useState('all')
  const [showCreateDialog, setShowCreateDialog] = useState(false)
  const [editingChallenge, setEditingChallenge] = useState<AdminChallenge | null>(null)

  const { data, isLoading, refetch } = useAdminChallenges({
    category: currentCategory === 'all' ? undefined : currentCategory,
    include_inactive: true,
  })
  const createChallenge = useCreateChallenge()
  const updateChallenge = useUpdateChallenge()
  const deleteChallenge = useDeleteChallenge()

  const handleDelete = async (id: string, name: string) => {
    if (!confirm(`确定要删除题目 "${name}" 吗？此操作不可恢复。`)) return

    try {
      await deleteChallenge.mutateAsync(id)
      toast.success('题目已删除')
    } catch (error) {
      toast.error('删除失败: ' + (error as Error).message)
    }
  }

  const handleToggleStatus = async (challenge: AdminChallenge) => {
    const newStatus = challenge.status === 'published' ? 'hidden' : 'published'
    try {
      await updateChallenge.mutateAsync({
        id: challenge.id,
        updates: { status: newStatus },
      })
      toast.success(newStatus === 'published' ? '题目已发布' : '题目已隐藏')
    } catch (error) {
      toast.error('更新失败: ' + (error as Error).message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">题目管理</h1>
        <div className="flex gap-2">
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isLoading}>
            <RefreshCw className={isLoading ? 'h-4 w-4 mr-2 animate-spin' : 'h-4 w-4 mr-2'} />
            刷新
          </Button>
          <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
            <DialogTrigger asChild>
              <Button size="sm">
                <Plus className="h-4 w-4 mr-2" />
                新建题目
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
              <DialogHeader>
                <DialogTitle>新建题目</DialogTitle>
              </DialogHeader>
              <ChallengeForm
                onSubmit={async (data) => {
                  await createChallenge.mutateAsync(data)
                  setShowCreateDialog(false)
                  toast.success('题目已创建')
                }}
                isLoading={createChallenge.isPending}
              />
            </DialogContent>
          </Dialog>
        </div>
      </div>

      {/* Category tabs */}
      <Tabs value={currentCategory} onValueChange={setCurrentCategory}>
        <TabsList>
          {CATEGORIES.map((cat) => (
            <TabsTrigger key={cat} value={cat} className="capitalize">
              {cat === 'all' ? '全部' : cat}
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>

      {/* Challenge list */}
      {isLoading ? (
        <div className="text-center py-8 text-muted-foreground">加载中...</div>
      ) : data?.challenges.length === 0 ? (
        <Card>
          <CardContent className="text-center py-8 text-muted-foreground">
            暂无题目
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {data?.challenges.map((challenge) => (
            <Card
              key={challenge.id}
              className={cn(
                challenge.status !== 'published' && 'opacity-60',
                editingChallenge?.id === challenge.id && 'border-primary'
              )}
            >
              <CardContent className="p-4">
                <div className="flex items-center gap-4">
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <Badge className={cn('text-white', categoryColors[challenge.category])}>
                        {challenge.category}
                      </Badge>
                      <span className="font-medium">{challenge.name}</span>
                      <Badge variant="outline">{statusLabels[challenge.status]}</Badge>
                      <span className={cn('text-sm', difficultyColors[challenge.difficulty])}>
                        {difficultyLabels[challenge.difficulty]}
                      </span>
                      {challenge.allow_debug && (
                        <span title="允许调试">
                          <Bug className="h-4 w-4 text-orange-500" />
                        </span>
                      )}
                    </div>
                    <div className="text-sm text-muted-foreground">
                      分数: {challenge.current_score} | 解出: {challenge.solve_count} | 
                      镜像: <code className="text-xs">{challenge.target_image}</code>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleToggleStatus(challenge)}
                      title={challenge.status === 'published' ? '隐藏' : '发布'}
                    >
                      {challenge.status === 'published' ? (
                        <Eye className="h-4 w-4" />
                      ) : (
                        <EyeOff className="h-4 w-4" />
                      )}
                    </Button>
                    <Dialog
                      open={editingChallenge?.id === challenge.id}
                      onOpenChange={(open) => setEditingChallenge(open ? challenge : null)}
                    >
                      <DialogTrigger asChild>
                        <Button variant="ghost" size="icon">
                          <Edit className="h-4 w-4" />
                        </Button>
                      </DialogTrigger>
                      <DialogContent className="max-w-2xl max-h-[90vh] overflow-y-auto">
                        <DialogHeader>
                          <DialogTitle>编辑题目: {challenge.name}</DialogTitle>
                        </DialogHeader>
                        <ChallengeForm
                          initialData={challenge}
                          onSubmit={async (data) => {
                            await updateChallenge.mutateAsync({
                              id: challenge.id,
                              updates: data,
                            })
                            setEditingChallenge(null)
                            toast.success('题目已更新')
                          }}
                          isLoading={updateChallenge.isPending}
                        />
                      </DialogContent>
                    </Dialog>
                    <Button
                      variant="ghost"
                      size="icon"
                      onClick={() => handleDelete(challenge.id, challenge.name)}
                      disabled={challenge.solve_count > 0}
                      title={challenge.solve_count > 0 ? '已有解出，无法删除' : '删除'}
                    >
                      <Trash2 className="h-4 w-4 text-destructive" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}

function ChallengeForm({
  initialData,
  onSubmit,
  isLoading,
}: {
  initialData?: AdminChallenge
  onSubmit: (data: any) => Promise<void>
  isLoading: boolean
}) {
  const [formData, setFormData] = useState({
    name: initialData?.name || '',
    category: initialData?.category || 'web',
    description: initialData?.description || '',
    target_image: initialData?.target_image || '',
    container_port: initialData?.container_port || 8080,
    flag: '',
    flag_type: initialData?.flag_type || 'static',
    difficulty: initialData?.difficulty || 'medium',
    base_score: initialData?.base_score || 100,
    bonus_score: initialData?.bonus_score || 400,
    decay_factor: initialData?.decay_factor || 0.1,
    status: initialData?.status || 'draft',
    allow_debug: initialData?.allow_debug ?? true,
  })

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    
    if (!formData.name || !formData.target_image) {
      toast.error('请填写必填字段')
      return
    }

    if (!initialData && !formData.flag) {
      toast.error('请输入 Flag')
      return
    }

    const submitData = { ...formData }
    if (!submitData.flag) {
      delete (submitData as any).flag
    }

    try {
      await onSubmit(submitData)
    } catch (error) {
      toast.error('操作失败: ' + (error as Error).message)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label>题目名称 *</Label>
          <Input
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="SQL Injection 101"
          />
        </div>
        <div className="space-y-2">
          <Label>分类 *</Label>
          <Select
            value={formData.category}
            onValueChange={(value) => setFormData({ ...formData, category: value })}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="web">Web</SelectItem>
              <SelectItem value="pwn">Pwn</SelectItem>
              <SelectItem value="reverse">Reverse</SelectItem>
              <SelectItem value="misc">Misc</SelectItem>
              <SelectItem value="crypto">Crypto</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="space-y-2">
        <Label>描述</Label>
        <Input
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          placeholder="题目描述..."
        />
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label>Docker 镜像 *</Label>
          <Input
            value={formData.target_image}
            onChange={(e) => setFormData({ ...formData, target_image: e.target.value })}
            placeholder="platform/challenge-sql:latest"
          />
        </div>
        <div className="space-y-2">
          <Label>容器端口</Label>
          <Input
            type="number"
            value={formData.container_port}
            onChange={(e) => setFormData({ ...formData, container_port: parseInt(e.target.value) })}
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label>Flag {!initialData && '*'}</Label>
          <Input
            value={formData.flag}
            onChange={(e) => setFormData({ ...formData, flag: e.target.value })}
            placeholder={initialData ? '留空保持不变' : 'FLAG{...}'}
          />
        </div>
        <div className="space-y-2">
          <Label>难度</Label>
          <Select
            value={formData.difficulty}
            onValueChange={(value) => setFormData({ ...formData, difficulty: value })}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="easy">简单</SelectItem>
              <SelectItem value="medium">中等</SelectItem>
              <SelectItem value="hard">困难</SelectItem>
              <SelectItem value="insane">地狱</SelectItem>
            </SelectContent>
          </Select>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="space-y-2">
          <Label>基础分</Label>
          <Input
            type="number"
            value={formData.base_score}
            onChange={(e) => setFormData({ ...formData, base_score: parseInt(e.target.value) })}
          />
        </div>
        <div className="space-y-2">
          <Label>奖励分</Label>
          <Input
            type="number"
            value={formData.bonus_score}
            onChange={(e) => setFormData({ ...formData, bonus_score: parseInt(e.target.value) })}
          />
        </div>
        <div className="space-y-2">
          <Label>衰减系数</Label>
          <Input
            type="number"
            step="0.01"
            value={formData.decay_factor}
            onChange={(e) => setFormData({ ...formData, decay_factor: parseFloat(e.target.value) })}
          />
        </div>
      </div>

      <div className="grid grid-cols-2 gap-4">
        <div className="space-y-2">
          <Label>状态</Label>
          <Select
            value={formData.status}
            onValueChange={(value) => setFormData({ ...formData, status: value })}
          >
            <SelectTrigger>
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="draft">草稿</SelectItem>
              <SelectItem value="published">已发布</SelectItem>
              <SelectItem value="hidden">已隐藏</SelectItem>
            </SelectContent>
          </Select>
        </div>
        <div className="space-y-2">
          <Label>调试模式</Label>
          <div className="flex items-center gap-2 h-10">
            <input
              type="checkbox"
              checked={formData.allow_debug}
              onChange={(e) => setFormData({ ...formData, allow_debug: e.target.checked })}
              className="h-4 w-4"
            />
            <span className="text-sm text-muted-foreground">允许选手调试此题目</span>
          </div>
        </div>
      </div>

      <Button type="submit" disabled={isLoading} className="w-full">
        {isLoading ? '保存中...' : initialData ? '更新题目' : '创建题目'}
      </Button>
    </form>
  )
}
