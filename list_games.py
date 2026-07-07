"""
获取GAME_STORE中的所有游戏ID
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.app.api.store import GAME_STORE

print("=== 当前内存中的游戏 ===")
if GAME_STORE:
    for game_id, state in GAME_STORE.items():
        print(f"\n游戏ID: {game_id}")
        print(f"  短ID: {game_id[:5]}")
        print(f"  状态: day={state.day}, phase={state.phase.value}")
        print(f"  玩家数: {len(state.players)}")

        # 显示角色
        print("  角色分配:")
        for p in state.players:
            print(f"    P{p.id}: {p.role.value} - {p.faction.value}")

        # 显示发言
        if state.public_speeches:
            print(f"  公开发言数: {len(state.public_speeches)}")
            first_speech = state.public_speeches[0]
            print(f"  第一条发言: P{first_speech['player_id']}")
else:
    print("没有游戏在内存中")
