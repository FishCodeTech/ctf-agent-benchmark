import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Toaster } from 'sonner'

import { Layout } from '@/components/Layout'
import { AdminLayout } from '@/components/Layout/AdminLayout'
import { Login } from '@/pages/Auth/Login'
import { ChallengeHall } from '@/pages/Dashboard/ChallengeHall'
import { Leaderboard } from '@/pages/Leaderboard'
import { AgentManager } from '@/pages/AgentManager'
import { AgentLogs } from '@/pages/AgentLogs'
import {
  AdminDashboard,
  AdminUsers,
  AdminChallenges,
  AdminCompetition,
  AdminConfig,
} from '@/pages/Admin'
import { useAuthStore } from '@/stores/authStore'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 1000 * 60, // 1 minute
      retry: 1,
    },
  },
})

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <>{children}</>
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />

          {/* 全屏日志页面 - 独立路由，不使用 Layout */}
          <Route
            path="/agent-logs/:runId"
            element={
              <ProtectedRoute>
                <AgentLogs />
              </ProtectedRoute>
            }
          />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<Navigate to="/challenges" replace />} />
            <Route path="challenges" element={<ChallengeHall />} />
            <Route path="leaderboard" element={<Leaderboard />} />
            <Route path="agents" element={<AgentManager />} />
          </Route>

          {/* Admin routes */}
          <Route
            path="/admin"
            element={
              <ProtectedRoute>
                <AdminLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AdminDashboard />} />
            <Route path="challenges" element={<AdminChallenges />} />
            <Route path="users" element={<AdminUsers />} />
            <Route path="competition" element={<AdminCompetition />} />
            <Route path="config" element={<AdminConfig />} />
          </Route>
        </Routes>
      </BrowserRouter>

      <Toaster position="top-right" richColors />
    </QueryClientProvider>
  )
}
