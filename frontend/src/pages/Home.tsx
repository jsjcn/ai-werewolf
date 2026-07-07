import { FastForward, LoaderCircle, Play, Plus } from "lucide-react";
import { HiddenInfoToggle } from "../components/HiddenInfoToggle";
import { WerewolfReplayHighlights } from "../components/WerewolfReplayHighlights";
import { useGameStore } from "../stores/gameStore";

export function Home() {
  const snapshot = useGameStore((state) => state.snapshot);
  const loading = useGameStore((state) => state.loading);
  const error = useGameStore((state) => state.error);
  const createGame = useGameStore((state) => state.createGame);
  const autoRun = useGameStore((state) => state.autoRun);
  const startGame = useGameStore((state) => state.startGame);

  return (
    <main className="roomShell whoisHomeShell">
      <header className="roomTopbar whoisTopbar">
        <div className="brandMark">AI GAME</div>
        <div className="roomBadge">
          <span>房间号</span>
          <strong>{snapshot ? snapshot.game_id.slice(0, 5) : "89147"}</strong>
        </div>
        <nav className="roomToolbar">
          <button className="toolButton primary" onClick={() => void startGame()} disabled={loading}>
            {loading ? <LoaderCircle size={18} className="spinIcon" /> : <Play size={18} />}
            开始游戏
          </button>
          <button className="toolButton" onClick={() => void createGame()} disabled={loading}>
            <Plus size={18} />
            建房
          </button>
          <button className="toolButton" onClick={() => void autoRun()} disabled={!snapshot || loading}>
            <FastForward size={18} />
            自动推进
          </button>
          <HiddenInfoToggle />
        </nav>
      </header>
      {error && <div className="error">{error}</div>}
      {loading && (
        <div className="statusLine">
          MiMo-V2.5 正在推进实时比赛，阶段完成后会刷新玩家发言、投票和技能交互。
        </div>
      )}
      <WerewolfReplayHighlights snapshot={snapshot} loading={loading} />
    </main>
  );
}
