"""
调试脚本：检查P3为什么会在第一天提到P6

根据用户反馈：
- 界面显示P3是狼人，P6是预言家
- P3在第一天第一个发言时提到了P6的"票型和发言节奏"
- 但此时P6还没有发言

这个脚本将：
1. 创建一个游戏并运行到第一天发言阶段
2. 检查P3的角色
3. 检查P3的第一次发言内容
4. 检查P3发言时P6是否已经发言
5. 检查P3的输入中是否包含了不应该看到的信息
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.game.engine import WerewolfEngine
from backend.app.game.state import GameConfig
from backend.app.game.context_projector import ContextProjector
from backend.app.harness.discussion_formatter import DiscussionFormatter

# 创建游戏
print("=== 创建游戏 ===")
engine = WerewolfEngine(GameConfig(num_players=6, use_llm=False, seed=12345))
state = engine.setup_game(set())

print(f"游戏ID: {state.game_id}")
print(f"当前阶段: day={state.day}, phase={state.phase.value}")
print()

# 显示角色分配
print("=== 角色分配 ===")
for p in state.players:
    print(f"P{p.id} ({p.name}): {p.role.value} - {p.faction.value}")
print()

# 找到P3和P6
p3 = state.get_player(3)
p6 = state.get_player(6)
print(f"P3角色: {p3.role.value}")
print(f"P6角色: {p6.role.value}")
print()

# 运行游戏直到第一天发言阶段
print("=== 推进游戏到第一天发言阶段 ===")
while state.day < 1 or state.phase.value != "speech":
    if state.status == "finished":
        print("游戏已结束，无法到达第一天发言阶段")
        sys.exit(1)
    engine.step(state)
    print(f"当前: day={state.day}, phase={state.phase.value}")

print()
print("=== 到达第一天发言阶段 ===")
print(f"当前发言顺序: {state.speech_order}")
print(f"下一个发言者: P{state.speech_order[0] if state.speech_order else 'None'}")
print()

# 检查此时的公开发言记录
print("=== 当前公开发言记录 ===")
if state.public_speeches:
    for speech in state.public_speeches:
        print(f"Day {speech['day']}, P{speech['player_id']}: {speech['speech'][:100]}...")
else:
    print("还没有任何公开发言")
print()

# 如果P3是第一个发言者，检查P3的输入
if state.speech_order and state.speech_order[0] == 3:
    print("=== P3是第一个发言者，检查P3的输入 ===")

    # 使用ContextProjector获取P3的观察
    projector = ContextProjector()
    p3_obs = projector.project(state, 3)

    print(f"P3的公开记忆视图:")
    if p3_obs.public.public_memory_view:
        print(f"  - 公开发言数: {len(p3_obs.public.public_memory_view.speeches)}")
        print(f"  - 公开投票数: {len(p3_obs.public.public_memory_view.votes)}")
        print(f"  - 公开死亡数: {len(p3_obs.public.public_memory_view.deaths)}")

    print(f"\nP3的私有记忆视图:")
    if p3_obs.private.private_memory_view:
        print(f"  - 玩家ID: {p3_obs.private.private_memory_view.player_id}")
        print(f"  - 角色: {p3_obs.private.private_memory_view.role}")
        print(f"  - 私有笔记数: {len(p3_obs.private.private_memory_view.private_notes)}")

    print(f"\nP3的狼队记忆视图:")
    if p3_obs.role_extras.team_memory_view:
        print(f"  - 狼人ID列表: {p3_obs.role_extras.team_memory_view.wolf_ids}")
        print(f"  - 夜间讨论数: {len(p3_obs.role_extras.team_memory_view.night_discussion_history)}")
    else:
        print("  - None (P3不是狼人)")

    # 使用DiscussionFormatter获取P3的完整输入
    print("\n=== P3的完整输入（DiscussionFormatter） ===")
    formatter = DiscussionFormatter()
    p3_input = formatter.format_for_agent(state, 3, 'speech')

    print("perceive消息:")
    for msg in p3_input['perceive'][:10]:  # 只显示前10条
        print(f"  [{msg['status']}] {msg.get('name', 'N/A')}: {str(msg.get('message', 'N/A'))[:80]}")

    # 检查是否有关于P6的信息
    perceive_str = str(p3_input['perceive'])
    if 'P6' in perceive_str or '6' in perceive_str:
        print("\n⚠️ 警告：P3的输入中包含P6相关信息！")
        print("搜索'P6'的结果:")
        for msg in p3_input['perceive']:
            msg_str = str(msg)
            if 'P6' in msg_str or 'player_id": 6' in msg_str:
                print(f"  发现: {msg}")
    else:
        print("\n✅ P3的输入中没有P6相关信息")
else:
    print(f"P3不是第一个发言者，第一个发言者是P{state.speech_order[0] if state.speech_order else 'None'}")
