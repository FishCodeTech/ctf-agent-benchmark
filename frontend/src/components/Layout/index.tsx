import { Outlet, Link, useLocation } from 'react-router-dom'
import { Trophy, Target, Box, LogOut, Settings, Cpu, Zap, ChevronRight } from 'lucide-react'
import { useCallback, useMemo, memo } from 'react'
import { Button } from '@/components/ui/button'
import { useAuthStore } from '@/stores/authStore'
import { usePlatformConfig } from '@/services/queries'
import { cn } from '@/lib/utils'

const navItems = [
  { path: '/challenges', label: '题目大厅', icon: Target, description: '挑战题目' },
  { path: '/leaderboard', label: '排行榜', icon: Trophy, description: '实时排名' },
  { path: '/agents', label: 'Agent & Token', icon: Box, description: '管理部署' },
] as const

// Memoized nav item component
const NavItem = memo(function NavItem({ 
  item, 
  isActive 
}: { 
  item: typeof navItems[number]
  isActive: boolean 
}) {
  const Icon = item.icon
  return (
    <Link
      to={item.path}
      className={cn(
        'group relative flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all duration-200',
        isActive
          ? 'nav-link-active text-primary'
          : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
      )}
    >
      <Icon className={cn(
        'h-4 w-4 transition-all duration-200',
        isActive && 'text-primary drop-shadow-[0_0_8px_hsl(168_100%_48%)]'
      )} />
      <span className="font-['Exo_2']">{item.label}</span>
      {isActive && (
        <ChevronRight className="h-3 w-3 ml-auto opacity-50" />
      )}
    </Link>
  )
})

// Animated logo component
const Logo = memo(function Logo({ platformName, platformLogo }: { platformName?: string; platformLogo?: string }) {
  // Split platform name for display - use first word as main title, rest as subtitle
  const displayName = platformName || 'LLM Agent Benchmark'
  const nameParts = displayName.split(' ')
  const mainTitle = nameParts.slice(0, 2).join(' ').toUpperCase()
  const subtitle = nameParts.slice(2).join(' ') || 'Platform'

  return (
    <Link to="/" className="flex items-center gap-3 group">
      <div className="relative">
        <div className="absolute inset-0 bg-primary/20 rounded-lg blur-xl group-hover:bg-primary/30 transition-colors duration-300" />
        {platformLogo ? (
          <img 
            src={platformLogo} 
            alt={displayName}
            className="relative w-10 h-10 rounded-lg object-contain"
          />
        ) : (
          <div className="relative flex items-center justify-center w-10 h-10 rounded-lg bg-gradient-to-br from-primary/20 to-secondary/20 border border-primary/30 group-hover:border-primary/50 transition-all duration-300">
            <Cpu className="h-5 w-5 text-primary group-hover:drop-shadow-[0_0_8px_hsl(168_100%_48%)] transition-all duration-300" />
          </div>
        )}
      </div>
      <div className="flex flex-col">
        <span className="text-lg font-bold font-['Orbitron'] tracking-wider gradient-text">
          {mainTitle}
        </span>
        <span className="text-[10px] text-muted-foreground font-['JetBrains_Mono'] tracking-widest uppercase">
          {subtitle}
        </span>
      </div>
    </Link>
  )
})

// User section component
const UserSection = memo(function UserSection({ 
  teamName, 
  isAdminUser, 
  onLogout 
}: { 
  teamName: string | undefined
  isAdminUser: boolean
  onLogout: () => void 
}) {
  return (
    <div className="flex items-center gap-3">
      {isAdminUser && (
        <Link to="/admin">
          <Button 
            variant="outline" 
            size="sm" 
            className="gap-2 border-secondary/50 text-secondary hover:bg-secondary/10 hover:border-secondary font-['Exo_2']"
          >
            <Settings className="h-3.5 w-3.5" />
            管理后台
          </Button>
        </Link>
      )}
      
      <div className="flex items-center gap-3 pl-3 border-l border-border">
        <div className="flex items-center gap-2">
          <div className="w-2 h-2 rounded-full bg-primary animate-pulse" />
          <span className="text-sm text-muted-foreground font-['JetBrains_Mono']">
            {teamName}
          </span>
        </div>
        
        <Button 
          variant="ghost" 
          size="icon" 
          onClick={onLogout}
          className="h-8 w-8 text-muted-foreground hover:text-destructive hover:bg-destructive/10"
        >
          <LogOut className="h-4 w-4" />
        </Button>
      </div>
    </div>
  )
})

export function Layout() {
  const location = useLocation()
  const { team, logout, isAdmin } = useAuthStore()
  const { data: platformConfig } = usePlatformConfig()

  const handleLogout = useCallback(() => {
    logout()
  }, [logout])

  const isAdminUser = useMemo(() => isAdmin(), [isAdmin])

  return (
    <div className="min-h-screen bg-background relative isolate">
      {/* Decorative elements - Using isolate to create new stacking context and lower z-index */}
      <div className="fixed inset-0 -z-10 pointer-events-none overflow-hidden">
        <div className="absolute inset-0 grid-pattern opacity-50" />
        <div className="absolute top-0 left-1/4 w-96 h-96 bg-primary/5 rounded-full blur-3xl" />
        <div className="absolute bottom-0 right-1/4 w-96 h-96 bg-secondary/5 rounded-full blur-3xl" />
      </div>

      {/* Header */}
      <header className="sticky top-0 z-50 border-b border-border/50 glass">
        <div className="container mx-auto flex h-16 items-center justify-between px-6">
          <div className="flex items-center gap-10">
            <Logo platformName={platformConfig?.name} platformLogo={platformConfig?.logo} />
            
            {/* Navigation */}
            <nav className="hidden md:flex items-center gap-1">
              {navItems.map((item) => (
                <NavItem 
                  key={item.path}
                  item={item}
                  isActive={location.pathname === item.path}
                />
              ))}
            </nav>
          </div>

          {/* User section */}
          <UserSection 
            teamName={team?.name}
            isAdminUser={isAdminUser}
            onLogout={handleLogout}
          />
        </div>
        
        {/* Decorative line */}
        <div className="absolute bottom-0 left-0 right-0 h-px bg-gradient-to-r from-transparent via-primary/50 to-transparent" />
      </header>

      {/* Main content */}
      <main className="relative container mx-auto px-6 py-8">
        <Outlet />
      </main>

      {/* Footer decoration */}
      <div className="fixed bottom-4 left-4 flex items-center gap-2 text-xs text-muted-foreground/50 font-['JetBrains_Mono']">
        <Zap className="h-3 w-3" />
        <span>v1.0.0</span>
      </div>
    </div>
  )
}
