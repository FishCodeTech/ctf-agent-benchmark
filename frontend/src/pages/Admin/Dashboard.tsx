import { memo, useMemo } from 'react'
import { RefreshCw, Users, Trophy, Flag, Box, AlertCircle, Activity, Cpu, Server, Zap } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { useAdminDashboard } from '@/services/adminQueries'
import { cn } from '@/lib/utils'

// Stat card component
const StatCard = memo(function StatCard({ 
  label, 
  value, 
  icon: Icon, 
  color = 'default' 
}: { 
  label: string
  value: string | number
  icon: typeof Users
  color?: 'default' | 'primary' | 'secondary' | 'success'
}) {
  const colorClasses = {
    default: 'text-foreground',
    primary: 'text-primary',
    secondary: 'text-secondary',
    success: 'text-emerald-400',
  }

  const iconBgClasses = {
    default: 'bg-muted',
    primary: 'bg-primary/20',
    secondary: 'bg-secondary/20',
    success: 'bg-emerald-500/20',
  }

  return (
    <Card className="cyber-card hover:border-primary/30 transition-all duration-300">
      <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
        <CardTitle className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
          {label}
        </CardTitle>
        <div className={cn('w-8 h-8 rounded-lg flex items-center justify-center', iconBgClasses[color])}>
          <Icon className={cn('h-4 w-4', colorClasses[color])} />
        </div>
      </CardHeader>
      <CardContent>
        <div className={cn('text-2xl font-bold font-["Orbitron"]', colorClasses[color])}>
          {value ?? '-'}
        </div>
      </CardContent>
    </Card>
  )
})

// Docker stat item component
const DockerStatItem = memo(function DockerStatItem({ 
  label, 
  value, 
  color = 'default' 
}: { 
  label: string
  value: number
  color?: 'default' | 'primary' | 'success'
}) {
  const colorClasses = {
    default: 'text-foreground',
    primary: 'text-primary',
    success: 'text-emerald-400',
  }

  return (
    <div className="text-center p-6 rounded-lg bg-muted/30 border border-border/50 hover:border-primary/30 transition-all duration-200">
      <div className={cn('text-3xl font-bold font-["Orbitron"]', colorClasses[color])}>
        {value}
      </div>
      <div className="text-xs text-muted-foreground font-['JetBrains_Mono'] mt-2 uppercase tracking-wider">
        {label}
      </div>
    </div>
  )
})

export function AdminDashboard() {
  const { data: stats, isLoading, refetch } = useAdminDashboard()

  const hasActiveCompetition = useMemo(
    () => Boolean(stats?.platform?.active_competition),
    [stats?.platform?.active_competition]
  )

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold font-['Exo_2']">管理仪表盘</h1>
          <p className="text-sm text-muted-foreground font-['JetBrains_Mono'] mt-1">
            ADMIN_DASHBOARD_OVERVIEW
          </p>
        </div>
        <Button 
          variant="outline" 
          size="sm" 
          onClick={() => refetch()} 
          disabled={isLoading}
          className="border-border/50 hover:border-primary/50 font-['Exo_2']"
        >
          <RefreshCw className={cn('h-4 w-4 mr-2', isLoading && 'animate-spin')} />
          刷新
        </Button>
      </div>

      {/* Competition Status */}
      {hasActiveCompetition && (
        <Card className="cyber-card border-secondary/50 bg-secondary/5">
          <CardContent className="p-4">
            <div className="flex items-center gap-4">
              <div className="w-10 h-10 rounded-lg bg-secondary/20 flex items-center justify-center">
                <Activity className="h-5 w-5 text-secondary" />
              </div>
              <div className="flex items-center gap-4 flex-1">
                <div className="flex items-center gap-2">
                  <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
                  <span className="font-medium font-['Exo_2']">当前比赛</span>
                </div>
                <span className="text-lg font-bold font-['Orbitron'] text-secondary">
                  {stats?.platform?.active_competition}
                </span>
                <Badge 
                  variant="outline" 
                  className="border-secondary/30 text-secondary font-['JetBrains_Mono'] text-xs"
                >
                  {stats?.platform?.competition_status}
                </Badge>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard 
          label="注册队伍" 
          value={stats?.platform?.total_teams ?? '-'} 
          icon={Users}
          color="primary"
        />
        <StatCard 
          label="题目数量" 
          value={stats?.platform?.total_challenges ?? '-'} 
          icon={Trophy}
          color="secondary"
        />
        <StatCard 
          label="总解题数" 
          value={stats?.platform?.total_solves ?? '-'} 
          icon={Flag}
          color="success"
        />
        <StatCard 
          label="提交次数" 
          value={stats?.platform?.total_submissions ?? '-'} 
          icon={Zap}
        />
      </div>

      {/* Docker Stats */}
      <Card className="cyber-card">
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
              <Server className="h-5 w-5 text-primary" />
            </div>
            <div>
              <CardTitle className="text-lg font-['Exo_2']">Docker 容器状态</CardTitle>
              <p className="text-xs text-muted-foreground font-['JetBrains_Mono'] mt-0.5">
                CONTAINER_STATUS_MONITOR
              </p>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {stats?.docker?.error ? (
            <div className="flex items-center gap-3 p-4 rounded-lg bg-destructive/10 border border-destructive/30">
              <AlertCircle className="h-5 w-5 text-destructive" />
              <span className="text-destructive font-['JetBrains_Mono'] text-sm">{stats.docker.error}</span>
            </div>
          ) : (
            <div className="grid grid-cols-3 gap-4">
              <DockerStatItem 
                label="运行中容器" 
                value={stats?.docker?.running_containers ?? 0}
              />
              <DockerStatItem 
                label="Agent 容器" 
                value={stats?.docker?.agent_containers ?? 0}
                color="primary"
              />
              <DockerStatItem 
                label="靶场容器" 
                value={stats?.docker?.target_containers ?? 0}
                color="success"
              />
            </div>
          )}
        </CardContent>
      </Card>

      {/* System Info */}
      <Card className="cyber-card border-border/30">
        <CardContent className="p-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Cpu className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm text-muted-foreground font-['JetBrains_Mono']">
                SYSTEM_VERSION: v1.0.0
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
              <span className="text-xs text-emerald-400 font-['JetBrains_Mono']">ALL_SYSTEMS_OPERATIONAL</span>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}
