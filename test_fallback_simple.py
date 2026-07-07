"""
简化测试：直接测试_speech方法的逻辑
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.harness.role_agents import HeuristicRoleAgent
from backend.app.game.context_projector import PublicObservation, PrivateObservation, RoleExtraObservation, Observation
from backend.app.belief.graph import SocialBeliefGraph

print("=== 测试fallback模板修复 ===")
print()

# 创建模拟的观察对象（没有公开发言和投票）
class MockPlayer:
    def __init__(self, player_id):
        self.id = player_id
        self.seat = player_id
        self.name = f"P{player_id}"
        self.alive = True

class MockPublicObs:
    def __init__(self):
        self.game_id = "test"
        self.day = 1
        self.phase = "speech"
        self.alive_players = [MockPlayer(i) for i in range(1, 7)]  # 6个存活玩家
        self.dead_players_public = []
        self.public_speeches = []  # 空的
        self.public_votes = []  # 空的
        self.public_claims = []
        self.announced_deaths = []
        self.current_speaker = None
        self.available_public_actions = []
        self.public_timeline = []
        self.public_memory_view = None

class MockPrivateObs:
    def __init__(self, player_id, role):
        self.self_player_id = player_id
        self.self_role = role
        self.self_faction = "wolf" if role == "werewolf" else "good"
        self.self_alive = True
        self.own_action_history = []
        self.own_skill_state = {}
        self.private_results = []
        self.allowed_private_actions = []
        self.private_memory_view = None

class MockRoleExtras:
    def __init__(self):
        self.wolf_teammates = []
        self.latest_check_result = None
        self.own_check_history = []
        self.team_memory_view = None

class MockObservation:
    def __init__(self, player_id, role):
        self.public = MockPublicObs()
        self.private = MockPrivateObs(player_id, role)
        self.role_extras = MockRoleExtras()

# 测试狼人在第一天的fallback发言
print("测试场景：狼人在第一天第一个发言（没有任何历史）")
print()

obs = MockObservation(player_id=3, role="werewolf")
belief = SocialBeliefGraph()
strategy = {}

heuristic = HeuristicRoleAgent()
action = heuristic._speech(obs, belief, strategy)

print("生成的发言:")
print(action.speech)
print()

# 检查是否包含不合理的表述
problematic_phrases = [
    "票型和发言节奏",
]

found_issues = []
for phrase in problematic_phrases:
    if phrase in action.speech:
        found_issues.append(phrase)

if found_issues:
    print(f"[FAIL] 测试失败：发言中包含不合理的表述: {found_issues}")
    print("在第一天没有任何发言和投票的情况下，不应该提到'票型和发言节奏'")
    exit(1)
else:
    print("[PASS] 测试通过：发言内容合理，没有提到不存在的'票型和发言节奏'")

print()
print("=== 现在测试有历史记录的情况 ===")
print()

# 添加一些历史记录
obs.public.public_speeches = [{"player_id": 1, "speech": "test"}]
obs.public.public_votes = [{"voter_id": 1, "target_id": 2}]

action2 = heuristic._speech(obs, belief, strategy)
print("生成的发言:")
print(action2.speech)
print()

if "票型和发言节奏" in action2.speech or "票型" in action2.speech:
    print("[PASS] 有历史记录时，可以提到票型和发言节奏")
else:
    print("[INFO] 有历史记录时，也可以不提到票型（取决于模板选择）")

print()
print("=== 测试完成 ===")
