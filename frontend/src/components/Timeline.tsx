import type { GameSnapshot } from "../api/client";

export function Timeline({ snapshot }: { snapshot: GameSnapshot }) {
  const events = snapshot.events.slice(-36).reverse();
  return (
    <section className="sidePanel">
      <h3>实时流程</h3>
      <div className="timeline">
        {events.map((event) => (
          <div className="timelineItem" key={String(event.id)}>
            <span>D{String(event.day)}</span>
            <strong>{eventTitle(event)}</strong>
            <small>{eventDetail(event)}</small>
          </div>
        ))}
      </div>
    </section>
  );
}

function eventTitle(event: Record<string, unknown>) {
  const type = String(event.event_type ?? "");
  const labels: Record<string, string> = {
    game_created: "匹配成功",
    phase_changed: "阶段切换",
    night_kill_selected: "狼人行动",
    seer_checked: "预言家查验",
    witch_used_medicine: "女巫用药",
    player_died: "玩家出局",
    last_words_spoken: `${String(event.actor_id ?? "?")}号遗言`,
    day_announced: "公布夜间信息",
    speech_added: `${String(event.actor_id ?? "?")}号发言`,
    vote_cast: `${String(event.actor_id ?? "?")}号投票`,
    player_exiled: "投票放逐",
    hunter_shot: "猎人开枪",
    game_ended: "游戏结束"
  };
  return labels[type] ?? type;
}

function eventDetail(event: Record<string, unknown>) {
  const type = String(event.event_type ?? "");
  const payload = ((event.public_payload ?? {}) as Record<string, unknown>) || {};
  if (type === "phase_changed") return phaseLabel(String(payload.phase ?? event.phase ?? ""));
  if (type === "speech_added") return shortText(String(payload.speech ?? ""), 46);
  if (type === "last_words_spoken") return shortText(String(payload.speech ?? ""), 46);
  if (type === "vote_cast") return `投给 ${String(event.target_id ?? "-")}号`;
  if (type === "day_announced") {
    const deaths = payload.announced_deaths;
    return Array.isArray(deaths) && deaths.length ? `昨夜死亡：${deaths.join("、")}` : "平安夜";
  }
  if (type === "player_died") return `${String(event.target_id ?? "?")}号出局`;
  if (type === "player_exiled") return `${String(event.target_id ?? "?")}号被放逐`;
  if (type === "game_ended") return `${winnerLabel(String(payload.winner ?? ""))}获胜`;
  return phaseLabel(String(event.phase ?? ""));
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
    speech: "轮流发言",
    vote: "投票",
    exile_resolution: "放逐结算",
    win_check: "胜负判定",
    game_end: "结束"
  };
  return labels[phase] ?? phase;
}

function winnerLabel(winner: string) {
  if (winner === "wolf") return "狼人阵营";
  if (winner === "good") return "好人阵营";
  return winner;
}

function shortText(value: string, maxLength: number) {
  return value.length > maxLength ? `${value.slice(0, maxLength)}...` : value;
}
