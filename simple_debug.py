"""
简化的调试脚本：使用pytest的测试辅助函数
"""
import sys
import os

# 添加backend到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# 使用测试中的辅助函数
from backend.tests.test_memory_system import _setup_state
from backend.app.game.context_projector import ContextProjector
from backend.app.harness.discussion_formatter import DiscussionFormatter
from backend.app.game.roles import Role

# 创建游戏
print("=== 创建游戏 ===")
engine, state = _setup_state(6)

print(f"游戏ID: {state.game_id}")
print(f"当前阶段: day={state.day}, phase={state.phase.value}")
print()

# 显示角色分配
print("=== 角色分配 ===")
for p in state.players:
    print(f"P{p.id} ({p.name}): {p.role.value} - {p.faction.value}")
print()

# 找到狼人和预言家
wolves = [p for p in state.players if p.role == Role.WEREWOLF]
seer = next((p for p in state.players if p.role == Role.SEER), None)

if wolves:
    print(f"狼人: {[f'P{w.id}' for w in wolves]}")
if seer:
    print(f"预言家: P{seer.id}")
print()

# 推进到第一天发言阶段
print("=== 推进游戏到第一天发言阶段 ===")
max_steps = 50
step_count = 0
while (state.day < 1 or state.phase.value != "speech") and step_count < max_steps:
    if state.status == "finished":
        print("游戏已结束")
        break
    engine.step(state)
    step_count += 1
    if step_count % 5 == 0:
        print(f"  步骤 {step_count}: day={state.day}, phase={state.phase.value}")

print(f"\n当前状态: day={state.day}, phase={state.phase.value}")
print(f"当前发言索引: {state.speech_index}")
print(f"当前发言者: P{state.current_speaker}" if state.current_speaker else "当前发言者: None")
print()

# 检查公开发言
print("=== 当前公开发言 ===")
if state.public_speeches:
    for i, speech in enumerate(state.public_speeches[:5]):
        print(f"{i+1}. Day {speech['day']}, P{speech['player_id']}: {speech['speech'][:80]}...")
else:
    print("还没有公开发言")
print()

# 如果有狼人，检查第一个狼人的输入
if wolves and state.phase.value == "speech":
    wolf = wolves[0]
    print(f"=== 检查 P{wolf.id}（狼人）的输入 ===")

    projector = ContextProjector()
    obs = projector.project(state, wolf.id)

    print(f"公开记忆: {len(obs.public.public_memory_view.speeches) if obs.public.public_memory_view else 0} 条发言")
    print(f"狼队记忆: {'有' if obs.role_extras.team_memory_view else '无'}")

    if obs.role_extras.team_memory_view:
        print(f"  狼人队友: {obs.role_extras.team_memory_view.wolf_ids}")
        print(f"  夜间讨论: {len(obs.role_extras.team_memory_view.night_discussion_history)} 条")

    # 使用DiscussionFormatter
    formatter = DiscussionFormatter()
    wolf_input = formatter.format_for_agent(state, wolf.id, 'speech')

    print(f"\nperceive消息数量: {len(wolf_input['perceive'])}")
    print("前10条perceive消息:")
    for i, msg in enumerate(wolf_input['perceive'][:10]):
        status = msg.get('status', 'unknown')
        name = msg.get('name', 'N/A')
        message = str(msg.get('message', 'N/A'))[:60]
        print(f"  {i+1}. [{status}] {name}: {message}")

    # 检查是否提到预言家
    if seer:
        perceive_str = str(wolf_input['perceive'])
        if f'P{seer.id}' in perceive_str or f'player_id": {seer.id}' in perceive_str:
            print(f"\n⚠️ 警告：狼人P{wolf.id}的输入中包含预言家P{seer.id}的信息！")
            print("相关消息:")
            for msg in wolf_input['perceive']:
                msg_str = str(msg)
                if f'P{seer.id}' in msg_str or f'player_id": {seer.id}' in msg_str:
                    print(f"  {msg}")
        else:
            print(f"\n✅ 狼人P{wolf.id}的输入中没有预言家P{seer.id}的特殊信息")

print("\n=== 调试完成 ===")
