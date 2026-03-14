import { useState } from 'react'
import { RefreshCw, Search, Ban, CheckCircle, Bug } from 'lucide-react'
import { toast } from 'sonner'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import {
  useAdminUsers,
  useUpdateUser,
  useBanUser,
  useUnbanUser,
  User,
} from '@/services/adminQueries'
import { cn } from '@/lib/utils'

const roleLabels: Record<string, string> = {
  admin: '管理员',
  author: '出题人',
  player: '选手',
}

const roleBadgeColors: Record<string, string> = {
  admin: 'bg-red-500',
  author: 'bg-purple-500',
  player: 'bg-blue-500',
}

export function AdminUsers() {
  const [search, setSearch] = useState('')
  const [roleFilter, setRoleFilter] = useState<string>('')
  const [page] = useState(1)

  const { data, isLoading, refetch } = useAdminUsers({
    page,
    page_size: 20,
    search: search || undefined,
    role: roleFilter || undefined,
  })

  const updateUser = useUpdateUser()
  const banUser = useBanUser()
  const unbanUser = useUnbanUser()

  const handleRoleChange = async (userId: string, newRole: string) => {
    try {
      await updateUser.mutateAsync({ userId, updates: { role: newRole } })
      toast.success('角色已更新')
    } catch (error) {
      toast.error('更新失败: ' + (error as Error).message)
    }
  }

  const handleToggleDebug = async (user: User) => {
    try {
      await updateUser.mutateAsync({
        userId: user.id,
        updates: { debug_enabled: !user.debug_enabled },
      })
      toast.success(user.debug_enabled ? '已关闭调试权限' : '已开启调试权限')
    } catch (error) {
      toast.error('更新失败: ' + (error as Error).message)
    }
  }

  const handleBan = async (userId: string, userName: string) => {
    const reason = prompt(`封禁用户 "${userName}" 的原因:`)
    if (!reason) return

    try {
      await banUser.mutateAsync({ userId, reason })
      toast.success('用户已封禁')
    } catch (error) {
      toast.error('封禁失败: ' + (error as Error).message)
    }
  }

  const handleUnban = async (userId: string) => {
    try {
      await unbanUser.mutateAsync(userId)
      toast.success('用户已解封')
    } catch (error) {
      toast.error('解封失败: ' + (error as Error).message)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">用户管理</h1>
        <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isLoading}>
          <RefreshCw className={isLoading ? 'h-4 w-4 mr-2 animate-spin' : 'h-4 w-4 mr-2'} />
          刷新
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="p-4">
          <div className="flex gap-4">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="搜索用户名或邮箱..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10"
              />
            </div>
            <Select value={roleFilter || 'all'} onValueChange={(v) => setRoleFilter(v === 'all' ? '' : v)}>
              <SelectTrigger className="w-40">
                <SelectValue placeholder="所有角色" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">所有角色</SelectItem>
                <SelectItem value="admin">管理员</SelectItem>
                <SelectItem value="author">出题人</SelectItem>
                <SelectItem value="player">选手</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardContent>
      </Card>

      {/* User List */}
      <Card>
        <CardHeader>
          <CardTitle>用户列表 ({data?.total ?? 0})</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="text-center py-8 text-muted-foreground">加载中...</div>
          ) : data?.users.length === 0 ? (
            <div className="text-center py-8 text-muted-foreground">暂无用户</div>
          ) : (
            <div className="space-y-2">
              {/* Header */}
              <div className="grid grid-cols-12 gap-4 px-4 py-2 text-sm font-medium text-muted-foreground border-b">
                <div className="col-span-3">用户名</div>
                <div className="col-span-3">邮箱</div>
                <div className="col-span-2">角色</div>
                <div className="col-span-1">调试</div>
                <div className="col-span-1">状态</div>
                <div className="col-span-2">操作</div>
              </div>

              {/* Rows */}
              {data?.users.map((user) => (
                <div
                  key={user.id}
                  className={cn(
                    'grid grid-cols-12 gap-4 px-4 py-3 rounded-lg items-center',
                    user.is_banned && 'bg-destructive/10'
                  )}
                >
                  <div className="col-span-3 font-medium">{user.name}</div>
                  <div className="col-span-3 text-sm text-muted-foreground">{user.email}</div>
                  <div className="col-span-2">
                    <Select
                      value={user.role}
                      onValueChange={(value) => handleRoleChange(user.id, value)}
                      disabled={updateUser.isPending}
                    >
                      <SelectTrigger className="h-8">
                        <Badge className={cn('text-white', roleBadgeColors[user.role])}>
                          {roleLabels[user.role] || user.role}
                        </Badge>
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="admin">管理员</SelectItem>
                        <SelectItem value="author">出题人</SelectItem>
                        <SelectItem value="player">选手</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="col-span-1">
                    <Button
                      variant={user.debug_enabled ? 'default' : 'outline'}
                      size="icon"
                      className="h-8 w-8"
                      onClick={() => handleToggleDebug(user)}
                      disabled={updateUser.isPending}
                      title={user.debug_enabled ? '调试已启用' : '调试未启用'}
                    >
                      <Bug className="h-4 w-4" />
                    </Button>
                  </div>
                  <div className="col-span-1">
                    {user.is_banned ? (
                      <Badge variant="destructive">已封禁</Badge>
                    ) : (
                      <Badge variant="outline" className="text-green-600">正常</Badge>
                    )}
                  </div>
                  <div className="col-span-2">
                    {user.is_banned ? (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => handleUnban(user.id)}
                        disabled={unbanUser.isPending}
                      >
                        <CheckCircle className="h-4 w-4 mr-1" />
                        解封
                      </Button>
                    ) : (
                      <Button
                        variant="destructive"
                        size="sm"
                        onClick={() => handleBan(user.id, user.name)}
                        disabled={banUser.isPending}
                      >
                        <Ban className="h-4 w-4 mr-1" />
                        封禁
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
