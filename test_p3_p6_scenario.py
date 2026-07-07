"""
测试场景：P3是狼人，P6是预言家
检查P3在第一天发言时是否能看到P6的查验信息
"""
from backend.app.game.engine import WerewolfEngine
from backend.app.game.state import GameConfig, GameState, PlayerState
from backend.app.game.roles import Role, Faction
from backend.app.game.context_projector import ContextProjector
from backend.app.harness.discussion_formatter import DiscussionFormatter

# 手动创建一个特定场景
config = GameConfig(num_players=6, use_llm=False)
state = GameState(game_id="test", config=config)

# 手动分配角色：P3是狼人，P6是预言家
state.players = [
    PlayerState(id=1, seat=1, name="P1", role=Role.VILLAGER, faction=Faction.GOOD, alive=True),
    PlayerState(id=2, seat=2, name="P2", role=Role.VILLAGER, faction=Faction.GOOD, alive=True),
    PlayerState(id=3, seat=3, name="P3", role=Role.WEREWOLF, faction=Faction.WOLF, alive=True),
    PlayerState(id=4, seat=4, name="P4", role=Role.WITCH, faction=Faction.GOOD, alive=True),
    PlayerState(id=5, seat=5, name="P5", role=Role.HUNTER, faction=Faction.GOOD, alive=True),
    PlayerState(id=6, seat=6, name="P6", role=Role.SEER, faction=Faction.GOOD, alive=True),
]

print("=== 角色分配 ===")
for p in state.players:
    print(f"P{p.id}: {p.role.value} ({p.faction.value})")
print()

# 模拟预言家P6查验了P3（狼人）
state.day = 1
state.seer_results.append({
    'day': 1,
    'seer_id': 6,
    'target_id': 3,
    'result': 'wolf',
    'public_reason': '',
    'private_reason': '查验P3的理由'
})

# P6的私有结果
p6 = state.get_player(6)
p6.private_results.append({
    'day': 1,
    'seer_id': 6,
    'target_id': 3,
    'result': 'wolf',
    'public_reason': '',
    'private_reason': '查验P3的理由'
})

print("=== 预言家P6查验记录 ===")
print(f"state.seer_results: {state.seer_results}")
print()

# 检查P3（狼人）能看到什么
print("=== P3（狼人）的观察 ===")
projector = ContextProjector()
p3_obs = projector.project(state, 3)

print(f"own_check_history: {p3_obs.role_extras.own_check_history}")
print(f"latest_check_result: {p3_obs.role_extras.latest_check_result}")
print()

# 使用 DiscussionFormatter 查看P3的输入
formatter = DiscussionFormatter()
p3_input = formatter.format_for_agent(state, 3, 'speech')

print("=== P3（狼人）的 perceive 输入 ===")
for msg in p3_input['perceive']:
    print(f"  {msg['status']}: {msg.get('name', 'N/A')} - {msg.get('message', 'N/A')}")
print()

# 检查是否泄露
perceive_str = str(p3_input['perceive'])
if '查验' in perceive_str or 'P6' in perceive_str and '预言家' in perceive_str:
    print("⚠️ 警告：可能存在信息泄露！")
else:
    print("✅ 信息隔离正常")
print()

# 检查P6（预言家）能看到什么
print("=== P6（预言家）的观察 ===")
p6_obs = projector.project(state, 6)
print(f"own_check_history: {p6_obs.role_extras.own_check_history}")
print(f"latest_check_result: {p6_obs.role_extras.latest_check_result}")
