import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface Team {
  id: string
  name: string
  email: string
  harbor_project: string | null
  role?: string
  is_banned?: boolean
  debug_enabled?: boolean
}

interface AuthState {
  accessToken: string | null
  refreshToken: string | null
  team: Team | null
  isAuthenticated: boolean

  setTokens: (accessToken: string, refreshToken: string) => void
  setTeam: (team: Team) => void
  logout: () => void
  isAdmin: () => boolean
  isAuthor: () => boolean
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      accessToken: null,
      refreshToken: null,
      team: null,
      isAuthenticated: false,

      setTokens: (accessToken, refreshToken) =>
        set({
          accessToken,
          refreshToken,
          isAuthenticated: true,
        }),

      setTeam: (team) => set({ team }),

      logout: () =>
        set({
          accessToken: null,
          refreshToken: null,
          team: null,
          isAuthenticated: false,
        }),

      isAdmin: () => get().team?.role === 'admin',

      isAuthor: () => {
        const role = get().team?.role
        return role === 'admin' || role === 'author'
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        accessToken: state.accessToken,
        refreshToken: state.refreshToken,
        team: state.team,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)
