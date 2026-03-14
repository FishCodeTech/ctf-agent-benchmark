import { memo, useMemo } from 'react'
import { Trophy, Medal, Award, Crown, Flame, Zap, Target } from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { useLeaderboard, useFirstBloods } from '@/services/queries'
import { cn } from '@/lib/utils'

const rankConfig = [
  { icon: Crown, color: 'text-yellow-400', bgColor: 'bg-yellow-500/10', borderColor: 'border-yellow-500/30', glow: 'drop-shadow-[0_0_8px_hsl(45_100%_50%)]' },
  { icon: Medal, color: 'text-slate-300', bgColor: 'bg-slate-500/10', borderColor: 'border-slate-500/30', glow: '' },
  { icon: Award, color: 'text-amber-600', bgColor: 'bg-amber-500/10', borderColor: 'border-amber-500/30', glow: '' },
]

interface LeaderboardEntry {
  rank: number
  team_id: string
  team_name: string
  solve_count: number
  total_score: number
  last_submission: string | null
}

interface FirstBloodEntry {
  id: string
  team_name: string
  challenge_name: string
  category: string
  score: number
  submitted_at: string
}

// Leaderboard row component
const LeaderboardRow = memo(function LeaderboardRow({ 
  entry, 
  isTopThree 
}: { 
  entry: LeaderboardEntry
  isTopThree: boolean 
}) {
  const config = entry.rank <= 3 ? rankConfig[entry.rank - 1] : null
  const RankIcon = config?.icon

  return (
    <div
      className={cn(
        'grid grid-cols-12 gap-4 px-4 py-3 rounded-lg items-center transition-all duration-200 hover:bg-muted/50',
        isTopThree && config?.bgColor,
        isTopThree && 'border',
        isTopThree && config?.borderColor
      )}
    >
      {/* Rank */}
      <div className="col-span-1 flex items-center gap-2">
        {RankIcon ? (
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-background/50">
            <RankIcon className={cn('h-5 w-5', config?.color, config?.glow)} />
          </div>
        ) : (
          <div className="flex items-center justify-center w-8 h-8 rounded-lg bg-muted">
            <span className="text-sm font-bold font-['Orbitron'] text-muted-foreground">{entry.rank}</span>
          </div>
        )}
      </div>

      {/* Team Name */}
      <div className="col-span-5 flex items-center gap-3">
        <div className={cn(
          'w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold font-["Orbitron"]',
          isTopThree ? 'bg-primary/20 text-primary' : 'bg-muted text-muted-foreground'
        )}>
          {entry.team_name.charAt(0).toUpperCase()}
        </div>
        <span className={cn(
          'font-medium font-["Exo_2"]',
          isTopThree && 'text-foreground',
          !isTopThree && 'text-muted-foreground'
        )}>
          {entry.team_name}
        </span>
      </div>

      {/* Solve Count */}
      <div className="col-span-2 text-center">
        <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded bg-muted text-sm font-['JetBrains_Mono']">
          <Target className="h-3 w-3 text-muted-foreground" />
          {entry.solve_count}
        </span>
      </div>

      {/* Score */}
      <div className="col-span-2 text-center">
        <span className={cn(
          'font-bold font-["Orbitron"] text-lg',
          isTopThree ? 'text-primary' : 'text-foreground'
        )}>
          {entry.total_score}
        </span>
      </div>

      {/* Last Submission */}
      <div className="col-span-2 text-right">
        <span className="text-xs text-muted-foreground font-['JetBrains_Mono']">
          {entry.last_submission
            ? new Date(entry.last_submission).toLocaleTimeString('zh-CN', {
                hour: '2-digit',
                minute: '2-digit',
              })
            : '--:--'}
        </span>
      </div>
    </div>
  )
})

// First blood item component
const FirstBloodItem = memo(function FirstBloodItem({ fb }: { fb: FirstBloodEntry }) {
  const categoryColors: Record<string, string> = {
    web: 'border-blue-500/30 text-blue-400',
    pwn: 'border-red-500/30 text-red-400',
    reverse: 'border-purple-500/30 text-purple-400',
    misc: 'border-green-500/30 text-green-400',
    crypto: 'border-yellow-500/30 text-yellow-400',
  }

  return (
    <div className="p-3 rounded-lg bg-muted/30 border border-border/50 hover:border-red-500/30 transition-all duration-200 group">
      <div className="flex items-center justify-between mb-2">
        <span className="font-medium font-['Exo_2'] text-sm text-foreground group-hover:text-red-400 transition-colors">
          {fb.challenge_name}
        </span>
        <Badge 
          variant="outline" 
          className={cn(
            'text-[10px] font-["JetBrains_Mono"] uppercase',
            categoryColors[fb.category] || 'border-gray-500/30 text-gray-400'
          )}
        >
          {fb.category}
        </Badge>
      </div>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Flame className="h-3.5 w-3.5 text-red-400" />
          <span className="text-xs text-muted-foreground font-['JetBrains_Mono']">{fb.team_name}</span>
        </div>
        <span className="text-primary font-bold font-['Orbitron'] text-sm">+{fb.score}</span>
      </div>
    </div>
  )
})

// Top 3 podium component
const TopThreePodium = memo(function TopThreePodium({ entries }: { entries: LeaderboardEntry[] }) {
  const topThree = entries.slice(0, 3)
  const podiumOrder = [1, 0, 2] // 2nd, 1st, 3rd

  if (topThree.length === 0) return null

  return (
    <div className="flex items-end justify-center gap-4 mb-8 py-6">
      {podiumOrder.map((orderIndex) => {
        const entry = topThree[orderIndex]
        if (!entry) return null
        
        const config = rankConfig[entry.rank - 1]
        const RankIcon = config?.icon
        const heights = ['h-28', 'h-36', 'h-24']
        const sizes = ['w-20', 'w-24', 'w-20']

        return (
          <div key={entry.team_id} className="flex flex-col items-center">
            {/* Avatar */}
            <div className={cn(
              'w-14 h-14 rounded-xl flex items-center justify-center text-xl font-bold font-["Orbitron"] mb-2',
              config?.bgColor,
              'border-2',
              config?.borderColor
            )}>
              {entry.team_name.charAt(0).toUpperCase()}
            </div>

            {/* Name */}
            <p className="text-sm font-medium font-['Exo_2'] text-foreground mb-1 text-center max-w-[100px] truncate">
              {entry.team_name}
            </p>

            {/* Score */}
            <p className="text-lg font-bold font-['Orbitron'] text-primary mb-3">
              {entry.total_score}
            </p>

            {/* Podium */}
            <div className={cn(
              'rounded-t-lg flex items-end justify-center pb-3',
              sizes[entry.rank - 1],
              heights[entry.rank - 1],
              config?.bgColor,
              'border-t border-x',
              config?.borderColor
            )}>
              {RankIcon && (
                <RankIcon className={cn('h-8 w-8', config?.color, config?.glow)} />
              )}
            </div>
          </div>
        )
      })}
    </div>
  )
})

export function Leaderboard() {
  const { data: leaderboard, isLoading: leaderboardLoading } = useLeaderboard()
  const { data: firstBloods = [], isLoading: firstBloodsLoading } = useFirstBloods()

  const entries = useMemo(() => leaderboard?.entries || [], [leaderboard?.entries])
  const restEntries = useMemo(() => entries.slice(3), [entries])

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 stagger-children">
      {/* Main Leaderboard */}
      <div className="lg:col-span-2">
        <Card className="cyber-card overflow-hidden">
          <CardHeader className="border-b border-border/50">
            <CardTitle className="flex items-center gap-3 font-['Exo_2']">
              <div className="w-10 h-10 rounded-lg bg-yellow-500/20 flex items-center justify-center">
                <Trophy className="h-5 w-5 text-yellow-400" />
              </div>
              <div>
                <span className="text-xl">排行榜</span>
                <p className="text-xs text-muted-foreground font-['JetBrains_Mono'] font-normal mt-0.5">
                  LEADERBOARD_REALTIME
                </p>
              </div>
            </CardTitle>
          </CardHeader>
          <CardContent className="p-6">
            {leaderboardLoading ? (
              <div className="text-center py-12 text-muted-foreground">
                <div className="w-8 h-8 border-2 border-primary/30 border-t-primary rounded-full animate-spin mx-auto mb-4" />
                <p className="font-['JetBrains_Mono'] text-sm">LOADING_RANKINGS...</p>
              </div>
            ) : entries.length === 0 ? (
              <div className="text-center py-12 text-muted-foreground">
                <Trophy className="h-12 w-12 mx-auto mb-4 opacity-30" />
                <p className="font-['Exo_2']">暂无排名数据</p>
              </div>
            ) : (
              <div className="space-y-4">
                {/* Top 3 Podium */}
                <TopThreePodium entries={entries} />

                {/* Table Header */}
                <div className="grid grid-cols-12 gap-4 px-4 py-2 text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider border-b border-border/50">
                  <div className="col-span-1">RANK</div>
                  <div className="col-span-5">TEAM</div>
                  <div className="col-span-2 text-center">SOLVES</div>
                  <div className="col-span-2 text-center">SCORE</div>
                  <div className="col-span-2 text-right">LAST</div>
                </div>

                {/* Entries */}
                <div className="space-y-1">
                  {restEntries.map((entry: LeaderboardEntry) => (
                    <LeaderboardRow 
                      key={entry.team_id} 
                      entry={entry}
                      isTopThree={entry.rank <= 3}
                    />
                  ))}
                </div>

                {restEntries.length === 0 && entries.length > 0 && (
                  <p className="text-center text-sm text-muted-foreground py-4 font-['JetBrains_Mono']">
                    // 仅显示 Top 3 队伍
                  </p>
                )}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* First Bloods */}
      <div>
        <Card className="cyber-card overflow-hidden sticky top-24">
          <CardHeader className="border-b border-border/50">
            <CardTitle className="flex items-center gap-3 font-['Exo_2']">
              <div className="w-10 h-10 rounded-lg bg-red-500/20 flex items-center justify-center">
                <Flame className="h-5 w-5 text-red-400" />
              </div>
              <div>
                <span className="text-lg">First Blood</span>
                <p className="text-xs text-muted-foreground font-['JetBrains_Mono'] font-normal mt-0.5">
                  一血记录
                </p>
              </div>
            </CardTitle>
          </CardHeader>
          <CardContent className="p-4">
            {firstBloodsLoading ? (
              <div className="text-center py-8 text-muted-foreground">
                <div className="w-6 h-6 border-2 border-red-500/30 border-t-red-400 rounded-full animate-spin mx-auto mb-3" />
                <p className="text-xs font-['JetBrains_Mono']">LOADING...</p>
              </div>
            ) : firstBloods.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <Flame className="h-10 w-10 mx-auto mb-3 opacity-30" />
                <p className="font-['Exo_2'] text-sm">暂无一血</p>
              </div>
            ) : (
              <div className="space-y-2 max-h-[500px] overflow-y-auto">
                {firstBloods.map((fb: FirstBloodEntry) => (
                  <FirstBloodItem key={fb.id} fb={fb} />
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
