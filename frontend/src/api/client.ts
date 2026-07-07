export type Player = {
  id: number;
  seat: number;
  name: string;
  alive: boolean;
  is_human: boolean;
  strategy_version?: string;
  claimed_role?: string | null;
  vote_target?: number | null;
  death_reason?: string | null;
  role?: string;
  faction?: string;
  strategy?: Record<string, unknown>;
};

export type GameSnapshot = {
  game_id: string;
  status: string;
  day: number;
  phase: string;
  winner?: string | null;
  winner_reason?: string;
  players: Player[];
  events: Array<Record<string, unknown>>;
  speeches: Array<Record<string, unknown>>;
  votes: Array<Record<string, unknown>>;
  wolf_chat?: Array<Record<string, unknown>>;
  belief?: {
    nodes?: Array<Record<string, unknown>>;
    edges?: Array<Record<string, unknown>>;
  };
  agent_profiles?: Record<string, Record<string, unknown>>;
  agent_traces?: Array<Record<string, unknown>>;
};

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      headers: { "Content-Type": "application/json" },
      ...init
    });
  } catch (error) {
    throw new Error(`无法连接后端服务 ${API_URL}：${error instanceof Error ? error.message : String(error)}`);
  }
  if (!response.ok) {
    const body = await response.text();
    let detail = body;
    try {
      const parsed = JSON.parse(body) as { detail?: unknown };
      detail = String(parsed.detail ?? body);
    } catch {
      detail = body;
    }
    throw new Error(`${response.status} ${response.statusText}${detail ? `：${detail}` : ""}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  createGame: () =>
    jsonFetch<GameSnapshot>("/api/games", {
      method: "POST",
      body: JSON.stringify({ seed: Date.now() % 1000000, use_llm: true, num_players: 6 })
    }),
  stepGame: (gameId: string) => jsonFetch<GameSnapshot>(`/api/games/${gameId}/step`, { method: "POST" }),
  autoRun: (gameId: string) => jsonFetch<GameSnapshot>(`/api/games/${gameId}/auto-run`, { method: "POST" }),
  getGame: (gameId: string, revealHidden: boolean) =>
    jsonFetch<GameSnapshot>(`/api/games/${gameId}?reveal_hidden=${revealHidden}`),
  getReport: (gameId: string) => jsonFetch<{ markdown: string }>(`/api/games/${gameId}/report`),
  getLeaderboard: () => jsonFetch<Array<Record<string, unknown>>>("/api/leaderboard"),
  runEvolution: () => jsonFetch<Record<string, unknown>>("/api/evolution/run", { method: "POST", body: "{}" }),
  getSelfEvaluation: () => jsonFetch<Record<string, unknown>>("/api/self-evaluation")
};
