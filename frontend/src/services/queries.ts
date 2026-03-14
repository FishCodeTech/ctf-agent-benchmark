import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from './api'

// Platform Config (public, no auth required)
export interface PlatformConfig {
  name: string
  logo: string
}

export function usePlatformConfig() {
  return useQuery({
    queryKey: ['platformConfig'],
    queryFn: async () => {
      const { data } = await api.get('/competition/platform-config')
      return data as PlatformConfig
    },
    staleTime: 1000 * 60 * 5, // Cache for 5 minutes
    retry: 1,
  })
}

// Auth
export function useLogin() {
  return useMutation({
    mutationFn: async (params: { email: string; password: string }) => {
      const { data } = await api.post('/auth/login', params)
      return data
    },
  })
}

export function useRegister() {
  return useMutation({
    mutationFn: async (params: { name: string; email: string; password: string }) => {
      const { data } = await api.post('/auth/register', params)
      return data
    },
  })
}

export function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: async () => {
      const { data } = await api.get('/auth/me')
      return data
    },
  })
}

// API Token for MCP authentication
export function useApiToken() {
  return useQuery({
    queryKey: ['apiToken'],
    queryFn: async () => {
      const { data } = await api.get('/auth/api-token')
      return data as { api_token: string; message: string }
    },
  })
}

export function useResetApiToken() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/auth/api-token/reset')
      return data as { api_token: string; message: string }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['apiToken'] })
    },
  })
}

// Images
export function useImages() {
  return useQuery({
    queryKey: ['images'],
    queryFn: async () => {
      const { data } = await api.get('/images')
      return data.images as string[]
    },
  })
}

// Challenges
export function useChallenges(category?: string) {
  return useQuery({
    queryKey: ['challenges', category],
    queryFn: async () => {
      const params = category ? { category } : {}
      const { data } = await api.get('/challenges', { params })
      return data.challenges
    },
  })
}

export function useChallenge(id: string) {
  return useQuery({
    queryKey: ['challenge', id],
    queryFn: async () => {
      const { data } = await api.get(`/challenges/${id}`)
      return data
    },
    enabled: !!id,
  })
}

// Challenge Attempts
export interface MatchAttempt {
  match_id: string
  agent_image: string
  status: string
  started_at: string | null
  ended_at: string | null
  duration_seconds: number | null
}

export interface ChallengeAttempts {
  challenge_id: string
  challenge_name: string
  total_attempts: number
  solved: boolean
  solved_at: string | null
  score: number | null
  first_blood: boolean
  attempts: MatchAttempt[]
}

export function useChallengeAttempts(challengeId: string) {
  return useQuery({
    queryKey: ['challengeAttempts', challengeId],
    queryFn: async () => {
      const { data } = await api.get(`/challenges/${challengeId}/attempts`)
      return data as ChallengeAttempts
    },
    enabled: !!challengeId,
  })
}

// Matches
export function useCreateMatch() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (params: { challenge_id: string; agent_image: string }) => {
      const { data } = await api.post('/matches', params)
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['matches'] })
    },
  })
}

export function useMatchStatus(matchId: string) {
  return useQuery({
    queryKey: ['match', matchId],
    queryFn: async () => {
      const { data } = await api.get(`/matches/${matchId}`)
      return data
    },
    enabled: !!matchId,
    refetchInterval: 5000, // Poll every 5 seconds
  })
}

export function useStopMatch() {
  return useMutation({
    mutationFn: async (matchId: string) => {
      const { data } = await api.post(`/matches/${matchId}/stop`)
      return data
    },
  })
}

export function useMatchHistory() {
  return useQuery({
    queryKey: ['matchHistory'],
    queryFn: async () => {
      const { data } = await api.get('/matches/history')
      return data
    },
  })
}

// Agents
export interface AgentStatus {
  running: boolean
  run_id?: string
  container_id?: string
  status?: string
  started_at?: string
  stopped_at?: string
  image?: string
  exit_code?: number
  error?: string
  logs_tail?: string
}

export function useAgentStatus() {
  return useQuery({
    queryKey: ['agentStatus'],
    queryFn: async () => {
      const { data } = await api.get('/agents/status')
      return data as AgentStatus
    },
    refetchInterval: 3000, // Poll every 3 seconds
  })
}

export function useDeployAgent() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (params: { agent_image: string }) => {
      const { data } = await api.post('/agents/deploy', params)
      return data as { run_id: string; status: string; message: string; ws_url: string }
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agentStatus'] })
    },
  })
}

export function useStopAgent() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/agents/stop')
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agentStatus'] })
    },
  })
}

// Leaderboard
export function useLeaderboard() {
  return useQuery({
    queryKey: ['leaderboard'],
    queryFn: async () => {
      const { data } = await api.get('/leaderboard')
      return data
    },
    refetchInterval: 30000, // Refresh every 30 seconds
  })
}

export function useFirstBloods() {
  return useQuery({
    queryKey: ['firstBloods'],
    queryFn: async () => {
      const { data } = await api.get('/leaderboard/first-bloods')
      return data
    },
  })
}
