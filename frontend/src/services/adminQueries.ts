import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './api'

// ============================================================================
// Types
// ============================================================================

export interface SystemConfig {
  key: string
  value: Record<string, any>
  category: string
  description: string | null
  updated_at: string
}

export interface User {
  id: string
  name: string
  email: string
  role: string
  is_banned: boolean
  banned_reason: string | null
  banned_at: string | null
  debug_enabled: boolean
  created_at: string
}

export interface AdminChallenge {
  id: string
  name: string
  category: string
  description: string | null
  base_score: number
  bonus_score: number
  decay_factor: number
  current_score: number
  target_image: string
  container_port: number
  container_env: Record<string, any>
  flag_type: string
  difficulty: string
  hints: Array<{ content: string; cost: number; unlocked_after_minutes: number }>
  attachments: Array<{ name: string; url: string }>
  status: string
  is_active: boolean
  allow_debug: boolean
  sort_order: number
  solve_count: number
  author_id: string | null
  created_at: string
  updated_at: string
}

export interface Competition {
  id: string
  name: string
  description: string | null
  start_time: string
  end_time: string
  freeze_time: string | null
  status: string
  computed_status: string
  is_active: boolean
  is_frozen: boolean
  time_remaining: number | null
  time_until_start: number | null
  allow_registration: boolean
  max_team_size: number
  flag_format: string | null
  settings: Record<string, any>
  created_at: string
  updated_at: string
}

export interface DashboardStats {
  platform: {
    total_teams: number
    total_challenges: number
    total_submissions: number
    total_solves: number
    active_competition: string | null
    competition_status: string | null
  }
  docker: {
    running_containers: number
    agent_containers: number
    target_containers: number
    error: string | null
  }
}

// ============================================================================
// Dashboard Stats
// ============================================================================

export function useAdminDashboard() {
  return useQuery({
    queryKey: ['admin', 'dashboard'],
    queryFn: async () => {
      const { data } = await api.get('/admin/stats/dashboard')
      return data as DashboardStats
    },
    refetchInterval: 10000, // Refresh every 10 seconds
  })
}

// ============================================================================
// System Config
// ============================================================================

export function useAdminConfigs(category?: string) {
  return useQuery({
    queryKey: ['admin', 'configs', category],
    queryFn: async () => {
      const params = category ? { category } : {}
      const { data } = await api.get('/admin/config', { params })
      return data as { configs: SystemConfig[]; total: number }
    },
  })
}

export function useUpdateConfig() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({ key, value }: { key: string; value: Record<string, any> }) => {
      const { data } = await api.put(`/admin/config/${key}`, { value })
      return data as SystemConfig
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'configs'] })
    },
  })
}

// ============================================================================
// Users
// ============================================================================

export function useAdminUsers(params?: {
  page?: number
  page_size?: number
  search?: string
  role?: string
  is_banned?: boolean
}) {
  return useQuery({
    queryKey: ['admin', 'users', params],
    queryFn: async () => {
      const { data } = await api.get('/admin/users', { params })
      return data as { users: User[]; total: number; page: number; page_size: number }
    },
  })
}

export function useUpdateUser() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      userId,
      updates,
    }: {
      userId: string
      updates: { role?: string; debug_enabled?: boolean }
    }) => {
      const { data } = await api.put(`/admin/users/${userId}`, updates)
      return data as User
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] })
    },
  })
}

export function useBanUser() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({ userId, reason }: { userId: string; reason: string }) => {
      const { data } = await api.post(`/admin/users/${userId}/ban`, { reason })
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] })
    },
  })
}

export function useUnbanUser() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (userId: string) => {
      const { data } = await api.post(`/admin/users/${userId}/unban`)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'users'] })
    },
  })
}

// ============================================================================
// Challenges
// ============================================================================

export function useAdminChallenges(params?: {
  category?: string
  status?: string
  include_inactive?: boolean
}) {
  return useQuery({
    queryKey: ['admin', 'challenges', params],
    queryFn: async () => {
      const { data } = await api.get('/admin/challenges', { params })
      return data as { challenges: AdminChallenge[]; total: number }
    },
  })
}

export function useAdminChallenge(id: string) {
  return useQuery({
    queryKey: ['admin', 'challenge', id],
    queryFn: async () => {
      const { data } = await api.get(`/admin/challenges/${id}`)
      return data as AdminChallenge
    },
    enabled: !!id,
  })
}

export function useCreateChallenge() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (challenge: Partial<AdminChallenge> & { flag: string }) => {
      const { data } = await api.post('/admin/challenges', challenge)
      return data as AdminChallenge
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'challenges'] })
    },
  })
}

export function useUpdateChallenge() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      id,
      updates,
    }: {
      id: string
      updates: Partial<AdminChallenge> & { flag?: string }
    }) => {
      const { data } = await api.put(`/admin/challenges/${id}`, updates)
      return data as AdminChallenge
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'challenges'] })
    },
  })
}

export function useDeleteChallenge() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.delete(`/admin/challenges/${id}`)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'challenges'] })
    },
  })
}

// ============================================================================
// Competition
// ============================================================================

export function useAdminCompetitions() {
  return useQuery({
    queryKey: ['admin', 'competitions'],
    queryFn: async () => {
      const { data } = await api.get('/admin/competition')
      return data as Competition[]
    },
  })
}

export function useActiveCompetition() {
  return useQuery({
    queryKey: ['admin', 'competition', 'active'],
    queryFn: async () => {
      const { data } = await api.get('/admin/competition/active')
      return data as Competition | null
    },
    refetchInterval: 30000, // Refresh every 30 seconds
  })
}

export function useCreateCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (competition: {
      name: string
      description?: string
      start_time: string
      end_time: string
      freeze_time?: string
      allow_registration?: boolean
      max_team_size?: number
      flag_format?: string
    }) => {
      const { data } = await api.post('/admin/competition', competition)
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
    },
  })
}

export function useUpdateCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      id,
      updates,
    }: {
      id: string
      updates: Partial<Competition>
    }) => {
      const { data } = await api.put(`/admin/competition/${id}`, updates)
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
    },
  })
}

export function useActivateCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.post(`/admin/competition/${id}/activate`)
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
      queryClient.invalidateQueries({ queryKey: ['admin', 'competition', 'active'] })
    },
  })
}

export function useDeactivateCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.post(`/admin/competition/${id}/deactivate`)
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
      queryClient.invalidateQueries({ queryKey: ['admin', 'competition', 'active'] })
    },
  })
}

export function useExtendCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({ id, minutes }: { id: string; minutes: number }) => {
      const { data } = await api.post(`/admin/competition/${id}/extend`, { minutes })
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
    },
  })
}

export function usePauseCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.post(`/admin/competition/${id}/pause`)
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
    },
  })
}

export function useResumeCompetition() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (id: string) => {
      const { data } = await api.post(`/admin/competition/${id}/resume`)
      return data as Competition
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['admin', 'competitions'] })
    },
  })
}

// ============================================================================
// Public Competition Status (no auth required)
// ============================================================================

export function useCompetitionStatus() {
  return useQuery({
    queryKey: ['competition', 'status'],
    queryFn: async () => {
      const { data } = await api.get('/competition/status')
      return data as {
        active: boolean
        mode?: string
        name?: string
        status?: string
        is_frozen?: boolean
        time_remaining?: number
        time_until_start?: number
        message?: string
      }
    },
    refetchInterval: 5000, // Refresh every 5 seconds for countdown
  })
}
