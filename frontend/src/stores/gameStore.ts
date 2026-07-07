import { create } from "zustand";
import { api, type GameSnapshot } from "../api/client";

const LIVE_STEP_DELAY_MS = 260;
const MAX_STEPS = 200;

const wait = (ms: number) => new Promise((resolve) => window.setTimeout(resolve, ms));

type Tab = "game" | "replay" | "leaderboard" | "evolution" | "self-eval";

type GameStore = {
  snapshot: GameSnapshot | null;
  revealHidden: boolean;
  activeTab: Tab;
  report: string;
  loading: boolean;
  error: string;
  setSnapshot: (snapshot: GameSnapshot) => void;
  setRevealHidden: (value: boolean) => void;
  setActiveTab: (tab: Tab) => void;
  createGame: () => Promise<void>;
  autoRun: () => Promise<void>;
  startGame: () => Promise<void>;
  loadReport: () => Promise<void>;
};

export const useGameStore = create<GameStore>((set, get) => ({
  snapshot: null,
  revealHidden: true,
  activeTab: "game",
  report: "",
  loading: false,
  error: "",
  setSnapshot: (snapshot) => set({ snapshot }),
  setRevealHidden: (value) => set({ revealHidden: value }),
  setActiveTab: (tab) => set({ activeTab: tab }),
  createGame: async () => {
    set({ loading: true, error: "", snapshot: null, report: "" });
    try {
      const snapshot = await api.createGame();
      set({ snapshot, loading: false, activeTab: "game" });
    } catch (error) {
      set({ error: String(error), loading: false });
    }
  },
  startGame: async () => {
    set({ loading: true, error: "", report: "", snapshot: null });
    try {
      let snapshot = await api.createGame();
      set({ snapshot, activeTab: "game" });
      for (let index = 0; index < MAX_STEPS && snapshot.status !== "finished"; index += 1) {
        snapshot = await api.stepGame(snapshot.game_id);
        set({ snapshot, activeTab: "game" });
        await wait(LIVE_STEP_DELAY_MS);
      }
      const report = snapshot.status === "finished" ? await api.getReport(snapshot.game_id) : { markdown: "" };
      set({ snapshot, report: report.markdown, loading: false, activeTab: "game" });
    } catch (error) {
      set({ error: String(error), loading: false });
    }
  },
  autoRun: async () => {
    const snapshot = get().snapshot;
    if (!snapshot) return;
    set({ loading: true, error: "" });
    try {
      const next = await api.autoRun(snapshot.game_id);
      set({ snapshot: next, loading: false, activeTab: "game" });
    } catch (error) {
      set({ error: String(error), loading: false });
    }
  },
  loadReport: async () => {
    const snapshot = get().snapshot;
    if (!snapshot) return;
    const report = await api.getReport(snapshot.game_id);
    set({ report: report.markdown, activeTab: "replay" });
  }
}));
