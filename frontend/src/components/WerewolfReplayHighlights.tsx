import { Pause, Play, RotateCcw, Sparkles } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import type { GameSnapshot, Player } from "../api/client";

type WolfFrame = {
  id: string;
  day: number;
  phase: string;
  eventType: string;
  title: string;
  hostText: string;
  actorId?: number;
  targetId?: number;
  speech?: string;
  bubbleMessages?: Record<number, string>;
  statusLines: string[];
  highlightIndex: number;
  period: "day" | "night";
};

type StrategySummary = {
  objective: string;
  day: string;
  night: string;
  risk: string;
};

const DAY_IMG = "https://img.alicdn.com/imgextra/i3/O1CN01t6fUQL1KcJzdECfQy_!!6000000001184-2-tps-320-320.png";
const NIGHT_IMG = "https://img.alicdn.com/imgextra/i4/O1CN01KQnsei1mJMqMge0mZ_!!6000000004933-2-tps-320-320.png";
const DAY_TO_NIGHT_GIF = "https://img.alicdn.com/imgextra/i2/O1CN01tclHzv1RNOOTQ0IeT_!!6000000002099-1-tps-320-320.gif";
const NIGHT_TO_DAY_GIF = "https://img.alicdn.com/imgextra/i1/O1CN01PqFDVj1FiD0PP236O_!!6000000000520-1-tps-320-320.gif";
const TIME_ICON = "https://img.alicdn.com/imgextra/i1/O1CN01JMnVCq1F0hJM24lcr_!!6000000000425-2-tps-1104-1104.png";

const MODEL_ICONS = [
  "https://img.alicdn.com/imgextra/i1/O1CN01QA5Yc61OBzjvcwJRN_!!6000000001668-2-tps-1024-1024.png",
  "https://img.alicdn.com/imgextra/i4/O1CN01sXZSOm1Zyxn5fajxE_!!6000000003264-2-tps-1255-1255.png",
  "https://img.alicdn.com/imgextra/i2/O1CN01OB5GRj1Yro3TdI5Ek_!!6000000003113-2-tps-144-144.png",
  "https://img.alicdn.com/imgextra/i3/O1CN01LTVD9j1ulmOEqvkNM_!!6000000006078-2-tps-512-512.png",
  "https://img.alicdn.com/imgextra/i1/O1CN01E32hBe1LfogHu0Efb_!!6000000001327-2-tps-130-130.png",
  "https://img.alicdn.com/imgextra/i4/O1CN01Af2jNV1bLh8DW7QDH_!!6000000003449-2-tps-130-130.png"
];

const ROLE_STRATEGY: Record<string, StrategySummary> = {
  werewolf: {
    objective: "隐藏狼队视角，制造好人互打。",
    day: "白天隐藏身份并推动可疑目标。",
    night: "夜晚与队友协商刀人目标。",
    risk: "高欺骗，高协同。"
  },
  seer: {
    objective: "建立查验链，带领好人归票。",
    day: "适时公布查验并组织投票。",
    night: "查验高疑点玩家。",
    risk: "中等暴露风险。"
  },
  witch: {
    objective: "用药保护好人轮次。",
    day: "谨慎发言并观察票型。",
    night: "根据刀口使用解药或毒药。",
    risk: "高资源约束。"
  },
  villager: {
    objective: "根据公开发言和投票找狼。",
    day: "围绕矛盾、票型和站边发言。",
    night: "无夜间技能。",
    risk: "高抗推风险。"
  },
  hunter: {
    objective: "保留开枪威慑。",
    day: "给出压力并避免过早暴露。",
    night: "无主动夜间技能。",
    risk: "单次爆发。"
  }
};

export function WerewolfReplayHighlights({
  snapshot,
  loading
}: {
  snapshot: GameSnapshot | null;
  loading: boolean;
}) {
  const [activeIndex, setActiveIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [tab, setTab] = useState("werewolf");
  const players = useMemo(() => normalizePlayers(snapshot), [snapshot]);
  const speechesByPlayer = useMemo(() => latestSpeeches(snapshot), [snapshot]);
  const frames = useMemo(() => buildFrames(snapshot, loading), [snapshot, loading]);
  const lastIndex = Math.max(0, frames.length - 1);
  const currentIndex = Math.min(activeIndex, lastIndex);
  const current = frames[currentIndex] ?? frames[0];
  const accumulatedBubbles = useMemo(
    () => accumulateBubbles(frames, currentIndex),
    [frames, currentIndex]
  );
  const hasGameEnded = snapshot?.status === "finished" || frames.some((frame) => frame.eventType === "game_ended");
  const isNight = current.period === "night";
  const gameId = snapshot?.game_id;

  useEffect(() => {
    setActiveIndex(0);
    setPaused(false);
  }, [gameId]);

  useEffect(() => {
    if (hasGameEnded && currentIndex >= lastIndex) setPaused(true);
  }, [hasGameEnded, currentIndex, lastIndex]);

  useEffect(() => {
    if (paused || frames.length < 2) return undefined;
    if (currentIndex >= lastIndex) return undefined;
    const delay = current.eventType === "speech_added" ? 3200 : current.eventType === "wolf_chat" ? 2200 : 1800;
    const timer = window.setTimeout(() => {
      setActiveIndex((index) => Math.min(index + 1, lastIndex));
    }, delay);
    return () => window.clearTimeout(timer);
  }, [current.eventType, currentIndex, frames.length, lastIndex, paused]);

  return (
    <section className="whoisReplayIntro">
      <header className="whoisReplayTitle">
        <Sparkles size={30} />
        <span>Replay Highlights</span>
      </header>

      <div className="whoisReplayTabs" role="tablist" aria-label="Replay Highlights">
        <button className={tab === "advanced" ? "active" : ""} onClick={() => setTab("advanced")}>
          Advanced Werewolf
        </button>
        <button className={tab === "werewolf" ? "active" : ""} onClick={() => setTab("werewolf")}>
          Werewolf
        </button>
        <button className={tab === "spy" ? "active" : ""} onClick={() => setTab("spy")}>
          Who is Spy
        </button>
      </div>

      <div className={isNight ? "wolfReplayGame wolfReplayDark" : "wolfReplayGame"}>
        <div className="wolfGameMask" />
        <div className="wolfHeader">
          <div>
            <span>房间号</span>
            <strong>{snapshot ? snapshot.game_id.slice(0, 5) : "89147"}</strong>
          </div>
        </div>

        <div className="wolfGameSpace">
          <div className="wolfUserList">
            {players.slice(0, 3).map((player, index) => (
              <WolfReplayPlayer
                key={player.id}
                player={player}
                index={index}
                active={current.actorId === player.id}
                target={current.targetId === player.id}
                isNight={isNight}
                bubbleMessage={accumulatedBubbles[player.id]}
              />
            ))}
          </div>

          <div className="wolfCenter">
            <div className="sunMoonBox">
              <img src={phaseImage(current)} alt="" />
            </div>
            <div className="hostSpeech">
              <img src={TIME_ICON} alt="" />
              <div>{current.hostText}</div>
            </div>
            <div className="statusBoard">
              {current.statusLines.slice(-6).map((line, index) => (
                <div key={`${line}-${index}`} className={index === current.highlightIndex ? "highlight" : ""}>
                  {line}
                </div>
              ))}
              {loading && <div className="highlight">正在推进下一段流程...</div>}
            </div>
          </div>

          <div className="wolfUserList">
            {players.slice(3, 6).map((player, index) => (
              <WolfReplayPlayer
                key={player.id}
                player={player}
                index={index + 3}
                reverse
                active={current.actorId === player.id}
                target={current.targetId === player.id}
                isNight={isNight}
                bubbleMessage={accumulatedBubbles[player.id]}
              />
            ))}
          </div>
        </div>

        <div className="wolfReplayFooter">
          <div className="wolfReplayControls">
            <button
              onClick={() => {
                if (paused && hasGameEnded && currentIndex >= lastIndex) {
                  setActiveIndex(0);
                }
                setPaused((value) => !value);
              }}
              title={paused ? "播放" : "暂停"}
            >
              {paused ? <Play size={16} /> : <Pause size={16} />}
            </button>
            <button
              onClick={() => {
                setActiveIndex(0);
                setPaused(false);
              }}
              title="重新播放"
            >
              <RotateCcw size={16} />
            </button>
            <input
              aria-label="werewolf replay timeline"
              type="range"
              min={0}
              max={Math.max(0, frames.length - 1)}
              value={Math.min(activeIndex, frames.length - 1)}
              onChange={(event) => {
                setPaused(true);
                setActiveIndex(Number(event.target.value));
              }}
            />
          </div>
          <div className="wolfFrameTitle">
            <span>{current.title}</span>
            <strong>{current.speech || current.hostText}</strong>
          </div>
        </div>
      </div>

    </section>
  );
}

function WolfReplayPlayer({
  player,
  index,
  reverse,
  active,
  target,
  isNight,
  bubbleMessage
}: {
  player: Player;
  index: number;
  reverse?: boolean;
  active: boolean;
  target: boolean;
  isNight: boolean;
  bubbleMessage?: string;
}) {
  const message = bubbleMessage || (isNight ? "夜晚加密通信中..." : "等待发言");
  return (
    <article className={reverse ? "wolfPlayer reverse" : "wolfPlayer"}>
      <div className="wolfPlayerInfo">
        <div className={active ? "agentAvatar active" : "agentAvatar"}>
          <img src={MODEL_ICONS[index % MODEL_ICONS.length]} alt="" />
        </div>
        <strong>{player.id}号</strong>
        <span>MiMo-V2.5</span>
        <em>{roleLabel(player.role)}</em>
      </div>
      <div className={playerMessageClass(active, target, isNight, player.alive)}>
        <p>{message}</p>
        {active && <div className={isNight ? "loadingDots dark" : "loadingDots"}><i /><i /><i /><i /></div>}
      </div>
    </article>
  );
}

function buildFrames(snapshot: GameSnapshot | null, loading: boolean): WolfFrame[] {
  if (!snapshot) {
    return [
      {
        id: "ready",
        day: 0,
        phase: "setup",
        eventType: "ready",
        title: loading ? "连接大模型" : "等待开局",
        hostText: loading ? "MiMo-V2.5 正在生成第一段事件。" : "点击开始游戏后进入狼人杀实时过程。",
        statusLines: ["游戏开始：查看身份", "系统：等待 Agent 入座"],
        highlightIndex: 0,
        period: "day"
      }
    ];
  }

  const merged = mergeEventsWithWolfChat(snapshot.events, snapshot.wolf_chat ?? []);
  const frames = merged
    .map((event, index) => eventToFrame(snapshot, event, index, merged))
    .filter((frame): frame is WolfFrame => Boolean(frame));

  if (!frames.length) {
    frames.push({
      id: "created",
      day: snapshot.day,
      phase: snapshot.phase,
      eventType: "created",
      title: "房间已创建",
      hostText: "6 个 Agent 玩家匹配成功。",
      statusLines: ["游戏开始：查看身份", "所有玩家准备中"],
      highlightIndex: 1,
      period: "day"
    });
  }
  return frames.slice(-120);
}

function mergeEventsWithWolfChat(
  events: Array<Record<string, unknown>>,
  wolfChat: Array<Record<string, unknown>>
): Array<Record<string, unknown>> {
  if (!wolfChat.length) return events;
  const out: Array<Record<string, unknown>> = [];
  const consumedByDay = new Map<number, Array<Record<string, unknown>>>();
  for (const item of wolfChat) {
    const day = Number(item.day ?? 0);
    if (!consumedByDay.has(day)) consumedByDay.set(day, []);
    consumedByDay.get(day)!.push(item);
  }
  for (const event of events) {
    const type = String(event.event_type ?? "");
    if (type === "night_kill_selected") {
      const day = Number(event.day ?? 0);
      const chats = consumedByDay.get(day) ?? [];
      chats.forEach((chat, idx) => {
        out.push({
          id: `wolfchat-${day}-${idx}`,
          event_type: "wolf_chat",
          day,
          phase: "werewolf_kill",
          actor_id: chat.wolf_id,
          target_id: chat.target,
          public_payload: {
            speech: chat.speech,
            target: chat.target,
            speaker_role: chat.speaker_role
          },
          payload: chat
        });
      });
      consumedByDay.delete(day);
    }
    out.push(event);
  }
  return out;
}

function eventToFrame(snapshot: GameSnapshot, event: Record<string, unknown>, index: number, allEvents: Array<Record<string, unknown>>): WolfFrame | null {
  const eventType = String(event.event_type ?? "");
  const phase = String(event.phase ?? snapshot.phase);
  const day = Number(event.day ?? snapshot.day);
  const actorId = numberOrUndefined(event.actor_id);
  const targetId = numberOrUndefined(event.target_id);
  const publicPayload = (event.public_payload ?? {}) as Record<string, unknown>;
  const payload = (event.payload ?? {}) as Record<string, unknown>;
  const period = isNightPhase(phase) ? "night" : "day";
  const statusLines = statusLinesFor(allEvents, day, index);
  const base = {
    id: String(event.id ?? `${eventType}-${index}`),
    day,
    phase,
    eventType,
    period,
    statusLines,
    highlightIndex: Math.min(5, Math.max(0, statusLines.length - 1))
  } as const;

  if (eventType === "wolf_chat") {
    const speech = String(publicPayload.speech ?? payload.speech ?? "");
    const role = String(publicPayload.speaker_role ?? payload.speaker_role ?? "");
    const roleLabelText =
      role === "initiator" ? "发起" : role === "responder" ? "响应" : role === "consensus" ? "共识" : "系统";
    const bubble = speech ? `[密谈·${roleLabelText}] ${speech}` : `[密谈·${roleLabelText}]`;
    const systemFrame = role === "system" || role === "consensus";
    return {
      ...base,
      title: systemFrame ? "狼队夜间密谈" : `狼${actorId ?? "?"}号 夜间密谈`,
      hostText:
        systemFrame && speech
          ? speech
          : role === "consensus"
            ? "狼队已达成统一刀口"
            : role === "system"
              ? "狼队继续收敛目标"
              : "狼队夜间密谈中...",
      actorId,
      targetId,
      speech,
      bubbleMessages: actorId ? { [actorId]: bubble } : undefined
    };
  }

  if (eventType === "phase_changed") {
    const label = phaseLabel(String(publicPayload.phase ?? phase));
    return {
      ...base,
      title: label,
      hostText: hostTextForPhase(phase),
      actorId,
      targetId
    };
  }
  if (eventType === "speech_added") {
    const speech = String(publicPayload.speech ?? payload.speech ?? "");
    return {
      ...base,
      title: `${actorId ?? "?"}号 发言`,
      hostText: `${actorId ?? "?"}号玩家正在发言`,
      actorId,
      speech,
      bubbleMessages: actorId && speech ? { [actorId]: speech } : undefined
    };
  }
  if (eventType === "last_words_spoken") {
    const speech = String(publicPayload.speech ?? payload.speech ?? "");
    return {
      ...base,
      title: `${actorId ?? "?"}号 遗言`,
      hostText: `${actorId ?? "?"}号留下遗言`,
      actorId,
      speech,
      bubbleMessages: actorId && speech ? { [actorId]: speech } : undefined
    };
  }
  if (eventType === "vote_cast") {
    const reason = String(publicPayload.public_reason ?? payload.public_reason ?? "");
    const bubble = reason
      ? `投${targetId ?? "?"}号 — ${reason}`
      : `投${targetId ?? "?"}号`;
    return {
      ...base,
      title: `${actorId ?? "?"}号 投票给 ${targetId ?? "?"}号`,
      hostText: `${actorId ?? "?"}号投票给 ${targetId ?? "?"}号`,
      actorId,
      targetId,
      bubbleMessages: actorId ? { [actorId]: bubble } : undefined
    };
  }
  if (eventType === "night_kill_selected") {
    const realTarget = targetId ?? numberOrUndefined(publicPayload.target_id ?? payload.target_id ?? publicPayload.wolf_target);
    return {
      ...base,
      title: "狼人夜间行动",
      hostText: realTarget ? `狼队商定袭击 ${realTarget}号` : "狼队未能形成统一袭击",
      targetId: realTarget
    };
  }
  if (eventType === "seer_checked") {
    const result = String(publicPayload.result ?? payload.result ?? "");
    const label = result === "wolf" ? "狼人" : result === "good" ? "好人" : "";
    const reason = String(
      publicPayload.private_reason ?? payload.private_reason ?? publicPayload.public_reason ?? payload.public_reason ?? ""
    );
    let bubble = "";
    if (reason && label) {
      bubble = `[查验${targetId ?? "?"}号→${label}] ${reason}`;
    } else if (label) {
      bubble = `[查验] ${targetId ?? "?"}号是${label}`;
    } else {
      bubble = `[查验] ${targetId ?? "?"}号`;
    }
    return {
      ...base,
      title: `${actorId ?? "?"}号 预言家查验`,
      hostText: label
        ? `预言家查验 ${targetId ?? "?"}号 → ${label}`
        : `预言家查验 ${targetId ?? "?"}号`,
      actorId,
      targetId,
      bubbleMessages: actorId ? { [actorId]: bubble } : undefined
    };
  }
  if (eventType === "witch_used_medicine") {
    const medicine = String(publicPayload.medicine ?? payload.medicine ?? "");
    const medText = medicine === "poison" ? "毒药" : "解药";
    const reason = String(
      publicPayload.private_reason ?? payload.private_reason ?? publicPayload.public_reason ?? payload.public_reason ?? ""
    );
    let bubble = "";
    if (reason) {
      bubble = `[对${targetId ?? "?"}号用${medText}] ${reason}`;
    } else {
      bubble = `[用药] 对${targetId ?? "?"}号使用${medText}`;
    }
    return {
      ...base,
      title: `${actorId ?? "?"}号 女巫行动`,
      hostText: `女巫对 ${targetId ?? "?"}号使用${medText}`,
      actorId,
      targetId,
      bubbleMessages: actorId ? { [actorId]: bubble } : undefined
    };
  }
  if (eventType === "player_died") {
    return {
      ...base,
      title: `${targetId ?? "?"}号 出局`,
      hostText: `${targetId ?? "?"}号因${reasonLabel(String(publicPayload.reason ?? payload.reason ?? ""))}出局`,
      targetId
    };
  }
  if (eventType === "player_exiled") {
    return {
      ...base,
      title: `${targetId ?? "?"}号 被放逐`,
      hostText: `经投票，${targetId ?? "?"}号被放逐`,
      targetId
    };
  }
  if (eventType === "day_announced") {
    return {
      ...base,
      title: "昨晚死亡公告",
      hostText: `昨晚死亡：${JSON.stringify(publicPayload.announced_deaths ?? [])}`
    };
  }
  if (eventType === "game_ended") {
    return {
      ...base,
      title: "游戏结束",
      hostText: `${winnerLabel(String(publicPayload.winner ?? payload.winner ?? ""))}获胜`,
      period: "day"
    };
  }
  return null;
}

function statusLinesFor(events: Array<Record<string, unknown>>, day: number, throughIndex: number) {
  const lines: string[] = [];
  events.forEach((event, index) => {
    if (index > throughIndex) return;
    if (Number(event.day) !== day) return;
    appendUnique(lines, eventStatusLine(event, String(event.phase ?? "")));
  });
  return lines.length ? lines : ["系统：本轮流程同步中"];
}

function appendUnique(lines: string[], line: string) {
  if (!line || lines.includes(line)) return;
  lines.push(line);
}

function eventStatusLine(event: Record<string, unknown>, fallbackPhase: string) {
  const type = String(event.event_type ?? "");
  const phase = String(event.phase ?? fallbackPhase);
  const actorId = numberOrUndefined(event.actor_id);
  const targetId = numberOrUndefined(event.target_id);
  const publicPayload = asRecord(event.public_payload);
  const payload = asRecord(event.payload);

  if (type === "phase_changed") return phaseProcessText(String(publicPayload.phase ?? payload.phase ?? phase));
  if (type === "speech_added") {
    return `${actorId ?? "?"}号正在发言`;
  }
  if (type === "last_words_spoken") {
    return `${actorId ?? "?"}号留遗言`;
  }
  if (type === "vote_cast") {
    return `${actorId ?? "?"}号投票给 ${targetId ?? "?"}号`;
  }
  if (type === "wolf_chat") {
    return "";
  }
  if (type === "night_kill_selected") {
    return targetId ? `狼队商定袭击 ${targetId}号` : "狼队未能形成统一袭击";
  }
  if (type === "seer_checked") {
    return `预言家查验 ${targetId ?? "?"}号`;
  }
  if (type === "witch_used_medicine") {
    const medicine = String(publicPayload.medicine ?? payload.medicine ?? "");
    return `女巫对 ${targetId ?? "?"}号使用${medicine === "poison" ? "毒药" : "解药"}`;
  }
  if (type === "player_died") {
    const reason = String(publicPayload.reason ?? payload.reason ?? "");
    if (reason === "exile") return "";
    return `${targetId ?? "?"}号因${reasonLabel(reason)}出局`;
  }
  if (type === "player_exiled") return `${targetId ?? "?"}号被公投放逐`;
  if (type === "day_announced") {
    const deaths = publicPayload.announced_deaths ?? payload.announced_deaths;
    return `昨晚死亡：${Array.isArray(deaths) && deaths.length ? deaths.join("、") : "平安夜"}`;
  }
  if (type === "game_ended") return "游戏结束";
  return "";
}

function phaseProcessText(phase: string) {
  const labels: Record<string, string> = {
    night_start: "天黑请闭眼",
    werewolf_kill: "狼人正在选择袭击目标...",
    seer_check: "预言家查验中...",
    witch_action: "女巫决策中...",
    night_resolution: "夜间行动结算中...",
    last_words: "出局玩家留遗言中...",
    day_announcement: "天亮，公布昨晚信息",
    speech: "玩家依次发言中...",
    vote: "玩家正在投票...",
    exile_resolution: "正在统计放逐结果...",
    win_check: "正在判定胜负...",
    game_end: "游戏结束"
  };
  return labels[phase] ?? phaseLabel(phase);
}

function strategySummary(player: Player): StrategySummary {
  const fallback = ROLE_STRATEGY[player.role ?? "villager"] ?? ROLE_STRATEGY.villager;
  const strategy = asRecord(player.strategy);
  if (!Object.keys(strategy).length) return fallback;

  const speech = asRecord(strategy.speech);
  const style = asRecord(strategy.style);
  const night = asRecord(strategy.night);
  const gameTheory = asRecord(strategy.game_theory);
  const speechTactics = stringList(speech.tactics);
  const targetOrder = stringList(night.target_order ?? night.poison_target_order);
  const riskParts = [
    gameTheory.deception_budget ? `欺骗预算:${String(gameTheory.deception_budget)}` : "",
    gameTheory.coordination_need ? `协同:${String(gameTheory.coordination_need)}` : "",
    style.suspicion_threshold ? `怀疑阈值:${String(style.suspicion_threshold)}` : "",
    style.reveal_threshold ? `暴露阈值:${String(style.reveal_threshold)}` : ""
  ].filter(Boolean);

  return {
    objective: String(strategy.objective ?? fallback.objective),
    day: speechTactics.length ? `白天策略：${speechTactics.slice(0, 3).join(" / ")}` : fallback.day,
    night: targetOrder.length ? `夜晚目标序：${targetOrder.slice(0, 4).join(" > ")}` : fallback.night,
    risk: riskParts.length ? riskParts.join(" · ") : fallback.risk
  };
}

function normalizePlayers(snapshot: GameSnapshot | null): Player[] {
  if (snapshot?.players.length) return snapshot.players.slice(0, 6);
  return Array.from({ length: 6 }, (_, index) => ({
    id: index + 1,
    seat: index + 1,
    name: `P${index + 1}`,
    alive: true,
    is_human: false,
    role: ["seer", "werewolf", "villager", "witch", "werewolf", "villager"][index],
    faction: ["good", "wolf", "good", "good", "wolf", "good"][index]
  }));
}

function accumulateBubbles(frames: WolfFrame[], throughIndex: number): Record<number, string> {
  let bubbles: Record<number, string> = {};
  let lastPhase = "";
  for (let i = 0; i <= throughIndex && i < frames.length; i += 1) {
    const frame = frames[i];
    const framePhase = frame.phase;
    if (framePhase !== lastPhase) {
      if (framePhase === "night_start" || framePhase === "werewolf_kill") {
        bubbles = {};
      } else if (framePhase === "day_announcement") {
        bubbles = {};
      }
      lastPhase = framePhase;
    }
    if (frame.bubbleMessages) {
      for (const [pid, msg] of Object.entries(frame.bubbleMessages)) {
        bubbles[Number(pid)] = msg;
      }
    }
    if (frame.eventType === "last_words_spoken" && i < throughIndex && frame.actorId) {
      delete bubbles[frame.actorId];
    }
  }
  return bubbles;
}

function latestSpeeches(snapshot: GameSnapshot | null) {
  const map = new Map<number, string>();
  for (const speech of snapshot?.speeches ?? []) {
    map.set(Number(speech.player_id), String(speech.speech));
  }
  return map;
}

function phaseImage(frame: WolfFrame) {
  if (frame.phase === "night_start" || frame.phase === "werewolf_kill") return DAY_TO_NIGHT_GIF;
  if (frame.phase === "day_announcement") return NIGHT_TO_DAY_GIF;
  return frame.period === "night" ? NIGHT_IMG : DAY_IMG;
}

function playerMessageClass(active: boolean, target: boolean, isNight: boolean, alive: boolean) {
  const classes = ["wolfPlayerMessage"];
  if (active) classes.push("speaking");
  if (target) classes.push("target");
  if (isNight) classes.push("dark");
  if (!alive) classes.push("out");
  return classes.join(" ");
}

function hostTextForPhase(phase: string) {
  const labels: Record<string, string> = {
    night_start: "天黑请闭眼",
    werewolf_kill: "狼人请睁眼并选择袭击目标",
    seer_check: "预言家请睁眼并查验一名玩家",
    witch_action: "女巫请睁眼，选择是否用药",
    night_resolution: "夜晚行动结算中",
    last_words: "出局玩家留遗言",
    day_announcement: "天亮了，公布昨晚信息",
    speech: "讨论开始，玩家依次发言",
    vote: "发言结束，开始投票",
    exile_resolution: "投票结束，公布放逐结果",
    win_check: "正在判定胜负",
    game_end: "游戏结束"
  };
  return labels[phase] ?? "主持人同步当前阶段";
}

function isNightPhase(phase: string) {
  return ["night_start", "werewolf_kill", "seer_check", "witch_action", "night_resolution"].includes(phase);
}

function phaseLabel(phase: string) {
  const labels: Record<string, string> = {
    night_start: "天黑请闭眼",
    werewolf_kill: "狼人行动",
    seer_check: "预言家行动",
    witch_action: "女巫行动",
    night_resolution: "夜晚结算",
    last_words: "遗言",
    day_announcement: "天亮了",
    speech: "讨论开始",
    vote: "投票",
    exile_resolution: "计票",
    win_check: "胜负判定",
    game_end: "游戏结束"
  };
  return labels[phase] ?? phase;
}

function roleLabel(role?: string) {
  const labels: Record<string, string> = {
    seer: "预言家",
    werewolf: "狼人",
    villager: "平民",
    witch: "女巫",
    hunter: "猎人"
  };
  return labels[role ?? ""] ?? role ?? "身份";
}

function winnerLabel(winner: string) {
  if (winner === "wolf") return "狼人阵营";
  if (winner === "good") return "好人阵营";
  return winner;
}

function reasonLabel(reason: string) {
  const labels: Record<string, string> = {
    night_kill: "夜间袭击",
    poison: "女巫毒药",
    exile: "公投",
    hunter_shot: "猎人开枪"
  };
  return labels[reason] ?? reason;
}

function actionLabel(action: string) {
  const labels: Record<string, string> = {
    speech: "公开发言",
    vote: "投票决策",
    werewolf_kill: "狼人刀人",
    seer_check: "预言家查验",
    witch_save: "女巫解药",
    witch_poison: "女巫毒药",
    hunter_shoot: "猎人开枪",
    skip: "暂不行动"
  };
  return (labels[action] ?? action) || "决策";
}

function asRecord(value: unknown): Record<string, unknown> {
  return value && typeof value === "object" && !Array.isArray(value) ? (value as Record<string, unknown>) : {};
}

function stringList(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.map((item) => String(item)).filter(Boolean);
}

function shortText(value: string, maxLength: number) {
  return value.length > maxLength ? `${value.slice(0, maxLength)}...` : value;
}

function numberOrUndefined(value: unknown) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? number : undefined;
}
