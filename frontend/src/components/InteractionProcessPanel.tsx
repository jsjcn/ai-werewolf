import type { GameSnapshot } from "../api/client";

export function InteractionProcessPanel({ snapshot }: { snapshot: GameSnapshot }) {
  const traces = snapshot.agent_traces ?? [];
  const profiles = Object.values(snapshot.agent_profiles ?? {});
  return (
    <section className="widePanel">
      <div className="panelTitle">
        <h3>系统交互</h3>
        <span className="muted">{profiles.length} 个 Agent</span>
      </div>
      <div className="agentProfileGrid">
        {profiles.map((profile) => {
          const persona = asRecord(profile.persona);
          const privateMind = asRecord(profile.private_mind);
          const speakingStyle = asStringArray(persona.speaking_style).slice(0, 2);
          const attentionBias = asStringArray(privateMind.attention_bias).slice(0, 2);
          return (
            <article className="agentProfile" key={String(profile.player_id)}>
              <strong>
                P{String(profile.player_id)} · {String(persona.name ?? profile.role)}
              </strong>
              <span className="personaSubtitle">
                {String(persona.nickname ?? "虚拟玩家")} · {String(persona.occupation ?? profile.role)}
              </span>
              <p className="personaImage">{String(persona.public_image ?? "稳定人设生成中")}</p>
              <div className="personaChips">
                {speakingStyle.map((item) => (
                  <span key={item}>{item}</span>
                ))}
                {attentionBias.map((item) => (
                  <span key={item}>{item}</span>
                ))}
              </div>
              <span>交互 {String(profile.turns_observed ?? 0)} · 兜底 {String(profile.fallback_count ?? 0)}</span>
              <span>投票集中度 {Number(profile.vote_focus ?? 0).toFixed(2)}</span>
            </article>
          );
        })}
      </div>
      <div className="interactionList">
        {traces.slice(-10).map((trace, index) => {
          const formatted = (trace.formatted_input ?? {}) as Record<string, unknown>;
          const interact = (formatted.interact ?? {}) as Record<string, unknown>;
          const action = (trace.action ?? {}) as Record<string, unknown>;
          return (
            <article className="interactionItem" key={index}>
              <header>
                <strong>
                  P{String(trace.player_id)} · D{String(trace.day)} · {String(trace.phase)}
                </strong>
                <span>{String(interact.status ?? "status")}</span>
              </header>
              <p>{String(interact.message ?? "")}</p>
              <code>{actionLabel(String(action.action_type))} → P{String(action.target_player_id ?? action.vote_target ?? "-")}</code>
            </article>
          );
        })}
      </div>
    </section>
  );
}

function actionLabel(action: string) {
  const labels: Record<string, string> = {
    speech: "发言",
    vote: "投票",
    werewolf_kill: "狼人刀人",
    seer_check: "预言家查验",
    witch_save: "女巫解药",
    witch_poison: "女巫毒药",
    hunter_shoot: "猎人开枪",
    skip: "跳过"
  };
  return labels[action] ?? action;
}

function asRecord(value: unknown): Record<string, unknown> {
  if (value && typeof value === "object" && !Array.isArray(value)) {
    return value as Record<string, unknown>;
  }
  return {};
}

function asStringArray(value: unknown): string[] {
  return Array.isArray(value) ? value.map((item) => String(item)) : [];
}
