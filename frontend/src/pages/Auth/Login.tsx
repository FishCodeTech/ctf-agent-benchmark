import { useState, useCallback, memo } from 'react'
import { useNavigate } from 'react-router-dom'
import { toast } from 'sonner'
import { Cpu, Terminal, Shield, Zap, Eye, EyeOff } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useLogin, useRegister, usePlatformConfig } from '@/services/queries'
import { useAuthStore } from '@/stores/authStore'
import { api } from '@/services/api'
import { cn } from '@/lib/utils'

// Animated background grid
const BackgroundGrid = memo(function BackgroundGrid() {
  return (
    <div className="fixed inset-0 overflow-hidden pointer-events-none">
      {/* Grid pattern */}
      <div className="absolute inset-0 grid-pattern opacity-50" />
      
      {/* Gradient orbs */}
      <div className="absolute top-1/4 -left-32 w-96 h-96 bg-primary/10 rounded-full blur-3xl animate-float" />
      <div className="absolute bottom-1/4 -right-32 w-96 h-96 bg-secondary/10 rounded-full blur-3xl animate-float" style={{ animationDelay: '2s' }} />
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-primary/5 rounded-full blur-3xl" />
      
      {/* Scan line effect */}
      <div className="absolute inset-0 opacity-30">
        <div className="absolute inset-0 bg-[linear-gradient(transparent_50%,_hsl(168_100%_48%/0.02)_50%)] bg-[length:100%_4px]" />
      </div>
      
      {/* Corner decorations */}
      <svg className="absolute top-8 left-8 w-24 h-24 text-primary/20" viewBox="0 0 100 100">
        <path d="M0 20 L0 0 L20 0" fill="none" stroke="currentColor" strokeWidth="2" />
        <path d="M0 40 L0 20 L20 20" fill="none" stroke="currentColor" strokeWidth="1" opacity="0.5" />
      </svg>
      <svg className="absolute top-8 right-8 w-24 h-24 text-primary/20" viewBox="0 0 100 100">
        <path d="M100 20 L100 0 L80 0" fill="none" stroke="currentColor" strokeWidth="2" />
        <path d="M100 40 L100 20 L80 20" fill="none" stroke="currentColor" strokeWidth="1" opacity="0.5" />
      </svg>
      <svg className="absolute bottom-8 left-8 w-24 h-24 text-primary/20" viewBox="0 0 100 100">
        <path d="M0 80 L0 100 L20 100" fill="none" stroke="currentColor" strokeWidth="2" />
        <path d="M0 60 L0 80 L20 80" fill="none" stroke="currentColor" strokeWidth="1" opacity="0.5" />
      </svg>
      <svg className="absolute bottom-8 right-8 w-24 h-24 text-primary/20" viewBox="0 0 100 100">
        <path d="M100 80 L100 100 L80 100" fill="none" stroke="currentColor" strokeWidth="2" />
        <path d="M100 60 L100 80 L80 80" fill="none" stroke="currentColor" strokeWidth="1" opacity="0.5" />
      </svg>
    </div>
  )
})

// Feature item component
const FeatureItem = memo(function FeatureItem({ 
  icon: Icon, 
  title, 
  description 
}: { 
  icon: typeof Terminal
  title: string
  description: string 
}) {
  return (
    <div className="flex items-start gap-3 p-3 rounded-lg bg-muted/30 border border-border/50 hover:border-primary/30 transition-colors duration-200">
      <div className="flex-shrink-0 w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center">
        <Icon className="h-4 w-4 text-primary" />
      </div>
      <div>
        <h4 className="text-sm font-medium text-foreground font-['Exo_2']">{title}</h4>
        <p className="text-xs text-muted-foreground mt-0.5">{description}</p>
      </div>
    </div>
  )
})

// Custom input with cyber styling
const CyberInput = memo(function CyberInput({
  id,
  type = 'text',
  placeholder,
  value,
  onChange,
  required,
  icon: Icon,
  showPasswordToggle,
  isPassword,
  onTogglePassword,
}: {
  id: string
  type?: string
  placeholder?: string
  value: string
  onChange: (e: React.ChangeEvent<HTMLInputElement>) => void
  required?: boolean
  icon?: typeof Terminal
  showPasswordToggle?: boolean
  isPassword?: boolean
  onTogglePassword?: () => void
}) {
  return (
    <div className="relative">
      {Icon && (
        <Icon className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
      )}
      <Input
        id={id}
        type={type}
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        required={required}
        className={cn(
          'cyber-input h-11',
          Icon && 'pl-10',
          showPasswordToggle && 'pr-10'
        )}
      />
      {showPasswordToggle && (
        <button
          type="button"
          onClick={onTogglePassword}
          className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground transition-colors"
        >
          {isPassword ? <Eye className="h-4 w-4" /> : <EyeOff className="h-4 w-4" />}
        </button>
      )}
    </div>
  )
})

export function Login() {
  const navigate = useNavigate()
  const { setTokens, setTeam } = useAuthStore()
  const login = useLogin()
  const register = useRegister()
  const { data: platformConfig } = usePlatformConfig()

  const [loginForm, setLoginForm] = useState({ email: '', password: '' })
  const [registerForm, setRegisterForm] = useState({ name: '', email: '', password: '' })
  const [showLoginPassword, setShowLoginPassword] = useState(false)
  const [showRegisterPassword, setShowRegisterPassword] = useState(false)

  // Parse platform name for display
  const displayName = platformConfig?.name || 'LLM Agent Benchmark'
  const nameParts = displayName.split(' ')
  const mainTitle = nameParts.slice(0, 2).join(' ').toUpperCase()
  const subtitle = nameParts.slice(2).join(' ') || 'Platform'

  const fetchAndSetTeam = useCallback(async () => {
    try {
      const { data } = await api.get('/auth/me')
      setTeam(data)
    } catch (error) {
      console.error('Failed to fetch team info:', error)
    }
  }, [setTeam])

  const handleLogin = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const result = await login.mutateAsync(loginForm)
      setTokens(result.access_token, result.refresh_token)
      await fetchAndSetTeam()
      toast.success('认证成功，正在进入系统...')
      navigate('/challenges')
    } catch (error: unknown) {
      const message = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '认证失败'
      toast.error(message)
    }
  }, [loginForm, login, setTokens, fetchAndSetTeam, navigate])

  const handleRegister = useCallback(async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      const result = await register.mutateAsync(registerForm)
      setTokens(result.access_token, result.refresh_token)
      await fetchAndSetTeam()
      toast.success('注册成功，欢迎加入！')
      navigate('/challenges')
    } catch (error: unknown) {
      const message = (error as { response?: { data?: { detail?: string } } })?.response?.data?.detail || '注册失败'
      toast.error(message)
    }
  }, [registerForm, register, setTokens, fetchAndSetTeam, navigate])

  return (
    <div className="min-h-screen flex items-center justify-center bg-background p-4">
      <BackgroundGrid />

      <div className="relative w-full max-w-5xl grid md:grid-cols-2 gap-8 items-center fade-in">
        {/* Left side - Branding */}
        <div className="hidden md:flex flex-col gap-8 p-8">
          {/* Logo */}
          <div className="flex items-center gap-4">
            <div className="relative">
              <div className="absolute inset-0 bg-primary/30 rounded-xl blur-xl" />
              {platformConfig?.logo ? (
                <img 
                  src={platformConfig.logo} 
                  alt={displayName}
                  className="relative w-16 h-16 rounded-xl object-contain"
                />
              ) : (
                <div className="relative flex items-center justify-center w-16 h-16 rounded-xl bg-gradient-to-br from-primary/20 to-secondary/20 border border-primary/50">
                  <Cpu className="h-8 w-8 text-primary drop-shadow-[0_0_10px_hsl(168_100%_48%)]" />
                </div>
              )}
            </div>
            <div>
              <h1 className="text-3xl font-bold font-['Orbitron'] tracking-wider gradient-text">
                {mainTitle}
              </h1>
              <p className="text-sm text-muted-foreground font-['JetBrains_Mono'] tracking-widest uppercase">
                {subtitle}
              </p>
            </div>
          </div>

          {/* Description */}
          <div className="space-y-4">
            <h2 className="text-xl font-semibold text-foreground font-['Exo_2']">
              AI Agent 安全能力评估平台
            </h2>
            <p className="text-muted-foreground leading-relaxed">
              通过真实的 CTF 靶场环境，评估 LLM Agent 的安全分析与渗透测试能力。
              采用 MCP 协议实现 Agent 自主规划与解题。
            </p>
          </div>

          {/* Features */}
          <div className="grid gap-3 stagger-children">
            <FeatureItem
              icon={Terminal}
              title="MCP 协议集成"
              description="标准化的 Agent 通信协议"
            />
            <FeatureItem
              icon={Shield}
              title="真实靶场环境"
              description="Web、Pwn、Reverse 等多种挑战"
            />
            <FeatureItem
              icon={Zap}
              title="实时评估反馈"
              description="自动化评分与排行系统"
            />
          </div>

          {/* Version info */}
          <div className="flex items-center gap-3 text-xs text-muted-foreground/50 font-['JetBrains_Mono']">
            <span>VERSION 1.0.0</span>
            <span className="w-1 h-1 rounded-full bg-primary/50" />
            <span>SECURE CONNECTION</span>
          </div>
        </div>

        {/* Right side - Login form */}
        <div className="relative">
          {/* Glow effect */}
          <div className="absolute -inset-1 bg-gradient-to-r from-primary/20 via-secondary/20 to-primary/20 rounded-2xl blur-xl opacity-50" />
          
          <Card className="relative cyber-card border-primary/20 backdrop-blur-sm">
            <CardHeader className="text-center pb-6">
              {/* Mobile logo */}
              <div className="md:hidden flex items-center justify-center gap-3 mb-4">
                {platformConfig?.logo ? (
                  <img 
                    src={platformConfig.logo} 
                    alt={displayName}
                    className="w-10 h-10 rounded-lg object-contain"
                  />
                ) : (
                  <div className="flex items-center justify-center w-10 h-10 rounded-lg bg-gradient-to-br from-primary/20 to-secondary/20 border border-primary/50">
                    <Cpu className="h-5 w-5 text-primary" />
                  </div>
                )}
                <span className="text-lg font-bold font-['Orbitron'] gradient-text">{mainTitle}</span>
              </div>
              
              <CardTitle className="text-xl font-['Exo_2'] font-semibold">
                系统认证
              </CardTitle>
              <CardDescription className="font-['JetBrains_Mono'] text-xs">
                ACCESS_CONTROL_PANEL
              </CardDescription>
            </CardHeader>

            <CardContent>
              <Tabs defaultValue="login" className="space-y-6">
                <TabsList className="grid w-full grid-cols-2 bg-muted/50">
                  <TabsTrigger 
                    value="login" 
                    className="font-['Exo_2'] data-[state=active]:bg-primary/20 data-[state=active]:text-primary"
                  >
                    登录
                  </TabsTrigger>
                  <TabsTrigger 
                    value="register"
                    className="font-['Exo_2'] data-[state=active]:bg-primary/20 data-[state=active]:text-primary"
                  >
                    注册
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="login" className="space-y-4">
                  <form onSubmit={handleLogin} className="space-y-4">
                    <div className="space-y-2">
                      <Label htmlFor="login-email" className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
                        邮箱地址
                      </Label>
                      <CyberInput
                        id="login-email"
                        type="email"
                        placeholder="agent@example.com"
                        value={loginForm.email}
                        onChange={(e) => setLoginForm(prev => ({ ...prev, email: e.target.value }))}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="login-password" className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
                        访问密钥
                      </Label>
                      <CyberInput
                        id="login-password"
                        type={showLoginPassword ? 'text' : 'password'}
                        placeholder="••••••••"
                        value={loginForm.password}
                        onChange={(e) => setLoginForm(prev => ({ ...prev, password: e.target.value }))}
                        required
                        showPasswordToggle
                        isPassword={!showLoginPassword}
                        onTogglePassword={() => setShowLoginPassword(prev => !prev)}
                      />
                    </div>
                    <Button 
                      type="submit" 
                      className="w-full h-11 cyber-btn bg-primary hover:bg-primary/90 text-primary-foreground font-['Orbitron'] text-sm tracking-wider"
                      disabled={login.isPending}
                    >
                      {login.isPending ? (
                        <span className="flex items-center gap-2">
                          <span className="w-4 h-4 border-2 border-primary-foreground/30 border-t-primary-foreground rounded-full animate-spin" />
                          认证中...
                        </span>
                      ) : (
                        '进入系统'
                      )}
                    </Button>
                  </form>
                </TabsContent>

                <TabsContent value="register" className="space-y-4">
                  <form onSubmit={handleRegister} className="space-y-4">
                    <div className="space-y-2">
                      <Label htmlFor="register-name" className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
                        战队名称
                      </Label>
                      <CyberInput
                        id="register-name"
                        placeholder="Team Alpha"
                        value={registerForm.name}
                        onChange={(e) => setRegisterForm(prev => ({ ...prev, name: e.target.value }))}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="register-email" className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
                        邮箱地址
                      </Label>
                      <CyberInput
                        id="register-email"
                        type="email"
                        placeholder="agent@example.com"
                        value={registerForm.email}
                        onChange={(e) => setRegisterForm(prev => ({ ...prev, email: e.target.value }))}
                        required
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor="register-password" className="text-xs font-['JetBrains_Mono'] text-muted-foreground uppercase tracking-wider">
                        访问密钥
                      </Label>
                      <CyberInput
                        id="register-password"
                        type={showRegisterPassword ? 'text' : 'password'}
                        placeholder="••••••••"
                        value={registerForm.password}
                        onChange={(e) => setRegisterForm(prev => ({ ...prev, password: e.target.value }))}
                        required
                        showPasswordToggle
                        isPassword={!showRegisterPassword}
                        onTogglePassword={() => setShowRegisterPassword(prev => !prev)}
                      />
                    </div>
                    <Button 
                      type="submit" 
                      className="w-full h-11 cyber-btn bg-secondary hover:bg-secondary/90 text-secondary-foreground font-['Orbitron'] text-sm tracking-wider"
                      disabled={register.isPending}
                    >
                      {register.isPending ? (
                        <span className="flex items-center gap-2">
                          <span className="w-4 h-4 border-2 border-secondary-foreground/30 border-t-secondary-foreground rounded-full animate-spin" />
                          注册中...
                        </span>
                      ) : (
                        '创建账户'
                      )}
                    </Button>
                  </form>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  )
}
