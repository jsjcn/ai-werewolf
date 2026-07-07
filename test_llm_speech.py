"""
重现用户报告的问题：
P3（狼人）在第一天第一个发言时提到P6（预言家）

这个脚本将：
1. 创建一个使用LLM的游戏
2. 推进到第一天发言阶段
3. 让第一个玩家发言
4. 检查发言内容是否泄露了不应该知道的信息
"""
import requests
import json
import time

API_URL = "http://localhost:8000"

print("=== 创建使用LLM的游戏 ===")
print("注意：这将调用真实的LLM API")
print()

response = requests.post(
    f"{API_URL}/api/games",
    json={"seed": 12345, "use_llm": True, "num_players": 6}
)

if response.status_code != 200:
    print(f"创建游戏失败: {response.status_code}")
    print(response.text)
    exit(1)

game_data = response.json()
game_id = game_data["game_id"]
print(f"游戏ID: {game_id}")
print()

# 显示角色分配
print("=== 角色分配 ===")
players_by_id = {}
for player in game_data["players"]:
    role = player.get("role", "未知")
    faction = player.get("faction", "未知")
    players_by_id[player['id']] = player
    print(f"P{player['id']} ({player['name']}): {role} - {faction}")
print()

# 找出狼人和预言家
wolves = [p for p in game_data["players"] if p.get("role") == "werewolf"]
seer = next((p for p in game_data["players"] if p.get("role") == "seer"), None)

print(f"狼人: {[f'P{w['id']}' for w in wolves]}")
if seer:
    print(f"预言家: P{seer['id']}")
print()

# 推进游戏到第一天发言阶段
print("=== 推进到第一天发言阶段 ===")
step_count = 0
while game_data["day"] < 1 or game_data["phase"] != "speech":
    if game_data["status"] == "finished":
        print("游戏已结束")
        exit(0)

    print(f"步骤 {step_count}: day={game_data['day']}, phase={game_data['phase']}")

    response = requests.post(f"{API_URL}/api/games/{game_id}/step")
    if response.status_code != 200:
        print(f"推进失败: {response.status_code}")
        print(response.text)
        exit(1)

    game_data = response.json()
    step_count += 1

    if step_count > 30:
        print("步骤过多，停止")
        break

    time.sleep(0.5)  # 避免请求过快

print(f"\n当前状态: day={game_data['day']}, phase={game_data['phase']}")
print()

# 检查狼人夜间讨论
print("=== 狼人夜间讨论 ===")
wolf_chat = game_data.get("wolf_chat", [])
if wolf_chat:
    for i, chat in enumerate(wolf_chat):
        day = chat.get("day", "?")
        player_id = chat.get("player_id", "?")
        content = chat.get("content", "")
        print(f"{i+1}. Day {day}, P{player_id}: {content}")
else:
    print("没有狼人夜间讨论记录")
print()

# 让第一个玩家发言
print("=== 让第一个玩家发言 ===")
response = requests.post(f"{API_URL}/api/games/{game_id}/step")
if response.status_code != 200:
    print(f"发言失败: {response.status_code}")
    print(response.text)
    exit(1)

game_data = response.json()
print()

# 检查第一条发言
speeches = game_data.get("speeches", [])
if speeches:
    first_speech = speeches[0]
    speaker_id = first_speech.get("player_id")
    content = first_speech.get("speech", "")
    day = first_speech.get("day", "?")

    speaker = players_by_id.get(speaker_id, {})
    speaker_role = speaker.get("role", "未知")

    print(f"第一个发言者: P{speaker_id} ({speaker_role})")
    print(f"发言内容:\n{content}")
    print()

    # 检查是否提到了其他玩家
    mentioned_players = []
    for pid in range(1, 7):
        if f"P{pid}" in content and pid != speaker_id:
            mentioned_players.append(pid)

    if mentioned_players:
        print(f"提到的玩家: {['P' + str(p) for p in mentioned_players]}")

        # 检查是否提到了预言家
        if seer and seer['id'] in mentioned_players:
            is_speaker_wolf = speaker_role == "werewolf"
            print(f"\n⚠️ 警告：{'狼人' if is_speaker_wolf else '玩家'}P{speaker_id}提到了预言家P{seer['id']}！")

            if is_speaker_wolf:
                print("\n这可能是信息泄露！狼人不应该在第一天就知道谁是预言家。")
                print("除非：")
                print("1. 这是随机猜测/瞎说")
                print("2. 预言家在夜间被查验（但预言家不能查验自己）")
                print("3. 存在信息泄露bug")
    else:
        print("没有提到其他玩家")
else:
    print("还没有发言记录")

print(f"\n游戏ID: {game_id}")
print("可以在浏览器中查看: http://localhost:5173")
