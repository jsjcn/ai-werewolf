import type { Player } from "../api/client";

type Props = {
  player: Player;
  index: number;
  total: number;
  revealHidden: boolean;
};

const roleLabel: Record<string, string> = {
  werewolf: "狼人",
  seer: "预言家",
  witch: "女巫",
  hunter: "猎人",
  villager: "村民"
};

export function PlayerSeat({ player, index, total, revealHidden }: Props) {
  const angle = (Math.PI * 2 * index) / total - Math.PI / 2;
  const x = 50 + Math.cos(angle) * 39;
  const y = 50 + Math.sin(angle) * 39;
  const faction = player.faction === "wolf" ? "wolf" : "good";
  return (
    <div
      className={`seat ${player.alive ? "alive" : "dead"} ${revealHidden ? faction : ""}`}
      style={{ left: `${x}%`, top: `${y}%` }}
    >
      <div className="seatId">P{player.id}</div>
      <div className="seatName">{player.name}</div>
      <div className="seatMeta">{player.alive ? "存活" : player.death_reason ?? "死亡"}</div>
      <div className="seatRole">{revealHidden && player.role ? roleLabel[player.role] ?? player.role : "身份隐藏"}</div>
      <div className="seatVote">{player.vote_target ? `投 P${player.vote_target}` : "未投票"}</div>
    </div>
  );
}

