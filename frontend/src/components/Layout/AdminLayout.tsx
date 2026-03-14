import { NavLink, Outlet, Navigate } from 'react-router-dom'
import { LayoutDashboard, Settings, Users, Trophy, Timer, Shield, ChevronLeft, Terminal, Cpu } from 'lucide-react'
import { memo, useMemo } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { usePlatformConfig } from '@/services/queries'
import { cn } from '@/lib/utils'

const adminNavItems = [
  { path: '/admin', icon: LayoutDashboard, label: '仪表盘', end: true },
  { path: '/admin/challenges', icon: Trophy, label: '题目管理' },
  { path: '/admin/users', icon: Users, label: '用户管理' },
  { path: '/admin/competition', icon: Timer, label: '比赛管理' },
  { path: '/admin/config', icon: Settings, label: '系统配置' },
] as const

// Nav item component
const AdminNavItem = memo(function AdminNavItem({ 
  item 
}: { 
  item: typeof adminNavItems[number] 
}) {
  return (
    <NavLink
      to={item.path}
      end={item.end}
      className={({ isActive }) =>
        cn(
          'group flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200',
          isActive
            ? 'nav-link-active text-secondary'
            : 'text-muted-foreground hover:text-foreground hover:bg-muted/50'
        )
      }
    >
      {({ isActive }) => (
        <>
          <item.icon className={cn(
            'h-4 w-4 transition-all duration-200',
            isActive && 'text-secondary drop-shadow-[0_0_8px_hsl(268_80%_60%)]'
          )} />
          <span className="font-['Exo_2']">{item.label}</span>
        </>
      )}
    </NavLink>
  )
})

export function AdminLayout() {
  const { team, isAdmin } = useAuthStore()
  const isAdminUser = useMemo(() => isAdmin(), [isAdmin])
  const { data: platformConfig } = usePlatformConfig()

  // Redirect non-admin users
  if (!isAdminUser) {
    return <Navigate to="/challenges" replace />
  }

  // Get short platform name for admin sidebar
  const platformShortName = platformConfig?.name?.split(' ').slice(0, 2).join(' ').toUpperCase() || 'ADMIN'

  return (
    <div className="min-h-screen bg-background relative isolate">
      {/* Decorative background */}
      <div className="fixed inset-0 -z-10 pointer-events-none overflow-hidden">
        <div className="absolute inset-0 grid-pattern opacity-50" />
        <div className="absolute top-0 right-1/4 w-96 h-96 bg-secondary/5 rounded-full blur-3xl" />
        <div className="absolute bottom-0 left-1/4 w-96 h-96 bg-primary/5 rounded-full blur-3xl" />
      </div>

      {/* Top bar */}
      <header className="sticky top-0 z-50 border-b border-border/50 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60">
        <div className="flex h-14 items-center px-6 gap-4">
          {/* Back link */}
          <NavLink
            to="/challenges"
            className="flex items-center gap-2 text-muted-foreground hover:text-primary transition-colors group"
          >
            <ChevronLeft className="h-4 w-4 group-hover:-translate-x-0.5 transition-transform" />
            <span className="text-sm font-['Exo_2']">返回前台</span>
          </NavLink>

          <div className="flex-1" />

          {/* Admin badge */}
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-secondary/10 border border-secondary/30">
            <Shield className="h-4 w-4 text-secondary" />
            <span className="text-sm font-medium font-['Exo_2'] text-secondary">管理后台</span>
          </div>

          {/* Team name */}
          <div className="flex items-center gap-2 text-sm text-muted-foreground font-['JetBrains_Mono']">
            <Terminal className="h-3.5 w-3.5" />
            {team?.name}
          </div>
        </div>
      </header>

      <div className="flex relative z-0">
        {/* Sidebar */}
        <aside className="w-56 border-r border-border/50 min-h-[calc(100vh-3.5rem)] p-4 relative z-20 bg-background">
          {/* Logo section */}
          <div className="flex items-center gap-3 mb-6 px-3">
            {platformConfig?.logo ? (
              <img 
                src={platformConfig.logo} 
                alt="Admin"
                className="w-8 h-8 rounded-lg object-contain"
              />
            ) : (
              <div className="w-8 h-8 rounded-lg bg-secondary/20 flex items-center justify-center">
                <Cpu className="h-4 w-4 text-secondary" />
              </div>
            )}
            <div>
              <span className="text-sm font-bold font-['Orbitron'] text-secondary">{platformShortName.length > 12 ? 'ADMIN' : platformShortName}</span>
              <p className="text-[10px] text-muted-foreground font-['JetBrains_Mono']">CONTROL_PANEL</p>
            </div>
          </div>

          {/* Navigation */}
          <nav className="space-y-1">
            {adminNavItems.map((item) => (
              <AdminNavItem key={item.path} item={item} />
            ))}
          </nav>
        </aside>

        {/* Main content */}
        <main className="flex-1 p-6 relative z-10">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
