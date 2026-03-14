import { create } from 'zustand'

interface Challenge {
  id: string
  name: string
  category: string
  score: number
  solves: number
  solved?: boolean
}

interface MatchState {
  // Agent images
  agentImages: string[]
  selectedAgent: string
  setSelectedAgent: (agent: string) => void
  setAgentImages: (images: string[]) => void

  // Challenges
  challenges: Challenge[]
  setChallenges: (challenges: Challenge[]) => void

  // Solved challenges
  solvedChallenges: Set<string>
  addSolved: (challengeId: string) => void
  setSolvedChallenges: (ids: string[]) => void

  // Current match
  activeMatch: string | null
  activeChallenge: Challenge | null
  setActiveMatch: (matchId: string | null, challenge?: Challenge | null) => void
}

export const useMatchStore = create<MatchState>((set) => ({
  // Agent images
  agentImages: [],
  selectedAgent: '',
  setSelectedAgent: (agent) => set({ selectedAgent: agent }),
  setAgentImages: (images) => set({ agentImages: images }),

  // Challenges
  challenges: [],
  setChallenges: (challenges) => set({ challenges }),

  // Solved challenges
  solvedChallenges: new Set(),
  addSolved: (challengeId) =>
    set((state) => ({
      solvedChallenges: new Set([...state.solvedChallenges, challengeId]),
    })),
  setSolvedChallenges: (ids) => set({ solvedChallenges: new Set(ids) }),

  // Current match
  activeMatch: null,
  activeChallenge: null,
  setActiveMatch: (matchId, challenge = null) =>
    set({ activeMatch: matchId, activeChallenge: challenge }),
}))
