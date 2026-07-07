"""
测试修复：验证fallback模板不会在第一天提到不存在的"票型和发言节奏"
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.tests.test_memory_system import _setup_state
from backend.app.game.context_projector import ContextProjector
from backend.app.harness.role_agents import HeuristicRoleAgent
from backend.app.game.actions import ActionType
from backend.app.belief.graph import SocialBeliefGraph
from backend.app.game.roles import Role

print("=== 测试fallback模板修复 ===")
print()

# 创建游戏
engine, state = _setup_state(6)

# 推进到第一天发言阶段
step_count = 0
while (state.day < 1 or state.phase.value != "speech") and step_count < 50:
    engine.step(state)
    step_count += 1

print(f"当前状态: day={state.day}, phase={state.phase.value}")
print(f"公开发言数: {len(state.public_speeches)}")
print(f"公开投票数: {len(state.public_votes)}")
print()

# 找到狼人
wolves = [p for p in state.players if p.role == Role.WEREWOLF]
if not wolves:
    print("没有狼人，测试失败")
    exit(1)

wolf = wolves[0]
print(f"测试玩家: P{wolf.id} (狼人)")
print()

# 获取观察
projector = ContextProjector()
obs = projector.project(state, wolf.id)

# 创建HeuristicRoleAgent并生成fallback发言
heuristic = HeuristicRoleAgent()
belief = SocialBeliefGraph()
strategy = {}

action = heuristic._speech(obs, belief, strategy)

print("=== Fallback生成的发言 ===")
print(action.speech)
print()

# 检查是否包含不合理的表述
problematic_phrases = [
    "票型和发言节奏",
    "票型",
    "发言节奏",
]

found_issues = []
for phrase in problematic_phrases:
    if phrase in action.speech:
        found_issues.append(phrase)

if found_issues:
    print(f"❌ 测试失败：发言中包含不合理的表述: {found_issues}")
    print("在第一天没有任何发言和投票的情况下，不应该提到这些内容")
else:
    print("✅ 测试通过：发言内容合理，没有提到不存在的票型和发言节奏")

print()
print("=== 测试完成 ===")
