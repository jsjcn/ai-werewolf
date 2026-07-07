"""
检查当前运行的游戏
通过API获取游戏数据，就像前端一样
"""
import requests
import json

API_URL = "http://localhost:8000"

# 尝试创建一个新游戏并运行到第一天
print("=== 创建新游戏 ===")
response = requests.post(
    f"{API_URL}/api/games",
    json={"seed": 999, "use_llm": False, "num_players": 6}
)

if response.status_code != 200:
    print(f"创建游戏失败: {response.status_code}")
    print(response.text)
    exit(1)

game_data = response.json()
game_id = game_data["game_id"]
print(f"游戏ID: {game_id}")
print(f"状态: day={game_data['day']}, phase={game_data['phase']}")
print()

# 显示角色分配
print("=== 角色分配 ===")
for player in game_data["players"]:
    role = player.get("role", "未知")
    faction = player.get("faction", "未知")
    print(f"P{player['id']} ({player['name']}): {role} - {faction}")
print()

# 推进游戏到第一天发言阶段
print("=== 推进到第一天发言阶段 ===")
max_steps = 20
for step in range(max_steps):
    if game_data["day"] >= 1 and game_data["phase"] == "speech":
        print(f"已到达第一天发言阶段 (步骤 {step})")
        break

    if game_data["status"] == "finished":
        print("游戏已结束")
        break

    # 执行一步
    response = requests.post(f"{API_URL}/api/games/{game_id}/step")
    if response.status_code != 200:
        print(f"推进失败: {response.status_code}")
        break

    game_data = response.json()
    if step % 3 == 0:
        print(f"  步骤 {step}: day={game_data['day']}, phase={game_data['phase']}")

print()
print(f"当前状态: day={game_data['day']}, phase={game_data['phase']}")
print()

# 检查公开发言
print("=== 公开发言记录 ===")
speeches = game_data.get("speeches", [])
if speeches:
    for i, speech in enumerate(speeches[:10]):
        day = speech.get("day", "?")
        player_id = speech.get("player_id", "?")
        content = speech.get("speech", "")[:100]
        print(f"{i+1}. Day {day}, P{player_id}: {content}...")
else:
    print("还没有公开发言")
print()

# 检查狼人夜间讨论
print("=== 狼人夜间讨论 ===")
wolf_chat = game_data.get("wolf_chat", [])
if wolf_chat:
    for i, chat in enumerate(wolf_chat[:5]):
        day = chat.get("day", "?")
        player_id = chat.get("player_id", "?")
        content = chat.get("content", "")[:100]
        print(f"{i+1}. Day {day}, P{player_id}: {content}...")
else:
    print("没有狼人夜间讨论记录")
print()

# 找出狼人和预言家
wolves = [p for p in game_data["players"] if p.get("role") == "werewolf"]
seer = next((p for p in game_data["players"] if p.get("role") == "seer"), None)

if wolves and seer:
    print(f"狼人: {[f'P{w['id']}' for w in wolves]}")
    print(f"预言家: P{seer['id']}")
    print()

    # 检查第一条发言是否来自狼人，并且是否提到了预言家
    if speeches:
        first_speech = speeches[0]
        first_speaker_id = first_speech.get("player_id")
        first_content = first_speech.get("speech", "")

        is_wolf = any(w["id"] == first_speaker_id for w in wolves)
        mentions_seer = f"P{seer['id']}" in first_content

        print(f"第一个发言者: P{first_speaker_id} ({'狼人' if is_wolf else '好人'})")
        print(f"是否提到预言家P{seer['id']}: {'是' if mentions_seer else '否'}")

        if is_wolf and mentions_seer:
            print(f"\n⚠️ 警告：狼人P{first_speaker_id}在第一条发言中提到了预言家P{seer['id']}！")
            print(f"发言内容: {first_content}")

print("\n=== 检查完成 ===")
print(f"游戏ID: {game_id}")
print("你可以在浏览器中访问这个游戏")
