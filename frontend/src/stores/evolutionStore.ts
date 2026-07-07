import { create } from "zustand";
import { api } from "../api/client";

type EvolutionStore = {
  leaderboard: Array<Record<string, unknown>>;
  evolution: Record<string, unknown> | null;
  selfEvaluation: Record<string, unknown> | null;
  loadLeaderboard: () => Promise<void>;
  runEvolution: () => Promise<void>;
  loadSelfEvaluation: () => Promise<void>;
};

export const useEvolutionStore = create<EvolutionStore>((set) => ({
  leaderboard: [],
  evolution: null,
  selfEvaluation: null,
  loadLeaderboard: async () => set({ leaderboard: await api.getLeaderboard() }),
  runEvolution: async () => set({ evolution: await api.runEvolution() }),
  loadSelfEvaluation: async () => set({ selfEvaluation: await api.getSelfEvaluation() })
}));

