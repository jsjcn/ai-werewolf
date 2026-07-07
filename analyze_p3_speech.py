"""
分析P3（狼人）为什么会提到P6的"票型和发言节奏"

检查点：
1. P3的输入中是否包含了P6的历史信息
2. 是否有夜间讨论提到了P6
3. 是否有其他信息泄露
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.game.engine import WerewolfEngine
from backend.app.game.state import GameConfig
from backend.app.game.context_projector import ContextProjector
from backend.app.harness.discussion_formatter import DiscussionFormatter
from backend.app.game.roles import Role

# 创建一个类似的游戏场景
print("=== 创建测试场景 ===")
print("模拟：P3是狼人，P6是预言家，预言家查验了P3")
print()

from backend.tests.test_memory_system import _setup_state

engine, state = _setup_state(6)

# 找到狼人和预言家
wolves = [p for p in state.players if p.role == Role.WEREWOLF]
seer = next((p for p in state.players if p.role == Role.SEER), None)

print(f"狼人: {[f'P{w.id}' for w in wolves]}")
print(f"预言家: P{seer.id if seer else 'None'}")
print()

# 推进到第一天发言阶段
print("=== 推进到第一天发言阶段 ===")
step_count = 0
while (state.day < 1 or state.phase.value != "speech") and step_count < 50:
    engine.step(state)
    step_count += 1

print(f"当前: day={state.day}, phase={state.phase.value}")
print()

# 检查第一个发言者
if wolves:
    wolf = wolves[0]
    print(f"=== 检查狼人P{wolf.id}的输入 ===")

    # 使用DiscussionFormatter获取输入
    formatter = DiscussionFormatter()
    wolf_input = formatter.format_for_agent(state, wolf.id, 'speech')

    print(f"perceive消息总数: {len(wolf_input['perceive'])}")
    print()

    # 检查是否有关于其他玩家的"票型"或"发言"信息
    print("=== 检查是否有其他玩家的历史信息 ===")
    for i, msg in enumerate(wolf_input['perceive']):
        msg_str = str(msg)
        # 检查是否提到了票型、发言、节奏等
        if any(keyword in msg_str for keyword in ['票型', '发言', '节奏', 'vote', 'speech']):
            print(f"{i+1}. {msg}")

    print()
    print("=== 检查公开发言记录 ===")
    print(f"public_speeches数量: {len(state.public_speeches)}")
    for speech in state.public_speeches[:5]:
        print(f"  Day {speech['day']}, P{speech['player_id']}: {speech['speech'][:50]}...")

    print()
    print("=== 检查公开投票记录 ===")
    print(f"public_votes数量: {len(state.public_votes)}")
    for vote in state.public_votes[:5]:
        print(f"  Day {vote.get('day', '?')}, P{vote.get('voter_id', '?')} -> P{vote.get('target_id', '?')}")

    print()
    print("=== 检查狼队夜间讨论 ===")
    if state.wolf_team_memory_v2:
        print(f"夜间讨论数量: {len(state.wolf_team_memory_v2.night_discussion_history)}")
        for disc in state.wolf_team_memory_v2.night_discussion_history[:5]:
            print(f"  Day {disc['day']}, P{disc['speaker_id']}: {disc['content'][:50]}...")
    else:
        print("没有狼队记忆")

    print()
    print("=== 结论 ===")
    if not state.public_speeches and not state.public_votes:
        print("✅ 第一天发言前，没有任何公开发言和投票记录")
        print("✅ 狼人不应该知道任何玩家的'票型和发言节奏'")
        print()
        print("如果LLM生成的发言提到了'P6的票型和发言节奏'，")
        print("这可能是：")
        print("1. LLM的幻觉/编造（最可能）")
        print("2. LLM基于prompt中的示例模板生成的")
        print("3. 信息泄露bug")
    else:
        print("⚠️ 发现了公开信息，需要进一步检查")
