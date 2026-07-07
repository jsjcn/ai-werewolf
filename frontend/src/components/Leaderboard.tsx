import { RefreshCw } from "lucide-react";
import { useEvolutionStore } from "../stores/evolutionStore";

export function Leaderboard() {
  const leaderboard = useEvolutionStore((state) => state.leaderboard);
  const loadLeaderboard = useEvolutionStore((state) => state.loadLeaderboard);
  return (
    <section className="widePanel">
      <div className="panelTitle">
        <h3>Leaderboard</h3>
        <button className="iconButton" title="刷新排行榜" onClick={() => void loadLeaderboard()}>
          <RefreshCw size={18} />
        </button>
      </div>
      <table>
        <thead>
          <tr>
            <th>Version</th>
            <th>Games</th>
            <th>Good</th>
            <th>Wolf</th>
            <th>Fallback</th>
          </tr>
        </thead>
        <tbody>
          {leaderboard.map((row, index) => (
            <tr key={index}>
              <td>{String(row.strategy_version)}</td>
              <td>{String(row.games_played)}</td>
              <td>{Number(row.good_win_rate ?? 0).toFixed(2)}</td>
              <td>{Number(row.wolf_win_rate ?? 0).toFixed(2)}</td>
              <td>{Number(row.fallback_rate ?? 0).toFixed(2)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

