import type { GameSnapshot } from "../api/client";
import { PlayerSeat } from "./PlayerSeat";

type Props = {
  snapshot: GameSnapshot;
  revealHidden: boolean;
};

export function GameBoard({ snapshot, revealHidden }: Props) {
  return (
    <section className="boardPanel">
      <div className="boardHeader">
        <div>
          <h2>对局 {snapshot.game_id.slice(0, 8)}</h2>
          <p>
            第 {snapshot.day} 天 · {phaseLabel(snapshot.phase)} · {statusLabel(snapshot.status)}
          </p>
        </div>
        <strong className={`winner ${snapshot.winner ?? ""}`}>
          {snapshot.winner ? `${winnerLabel(snapshot.winner)}获胜` : "进行中"}
        </strong>
      </div>
      <div className="table">
        <div className="tableCore">
          <span>AI Werewolf</span>
          <small>{snapshot.winner_reason || "MiMo-V2.5"}</small>
        </div>
        {snapshot.players.map((player, index) => (
          <PlayerSeat
            key={player.id}
            player={player}
            index={index}
            total={snapshot.players.length}
            revealHidden={revealHidden}
          />
        ))}
      </div>
    </section>
  );
}

function phaseLabel(phase: string) {
  const labels: Record<string, string> = {
    setup: "准备",
    night_start: "夜晚开始",
    werewolf_kill: "狼人交流与刀人",
    seer_check: "预言家查验",
    witch_action: "女巫行动",
    night_resolution: "夜间结算",
    last_words: "遗言",
    day_announcement: "白天公告",
    speech: "发言",
    vote: "投票",
    exile_resolution: "放逐结算",
    win_check: "胜负判定",
    game_end: "结束"
  };
  return labels[phase] ?? phase;
}

function statusLabel(status: string) {
  if (status === "finished") return "已结束";
  if (status === "running") return "进行中";
  return "等待中";
}

function winnerLabel(winner: string) {
  if (winner === "wolf") return "狼人阵营";
  if (winner === "good") return "好人阵营";
  return winner;
}
