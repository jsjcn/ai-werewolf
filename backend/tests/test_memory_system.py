"""
Tests for the three-layer memory system.

This test suite verifies that:
1. PublicMemory is visible to all players
2. PlayerPrivateMemory is isolated per player
3. WolfTeamMemory is only visible to werewolves
4. Public expressions cannot access private memory
5. Information isolation is strictly enforced
"""

from __future__ import annotations

import json

from app.game.context_projector import ContextProjector
from app.game.engine import WerewolfEngine
from app.game.memory import PlayerPrivateMemory, PublicMemory, WolfTeamMemory
from app.game.memory_updater import MemoryUpdater
from app.game.public_safety import PublicSafetyGuard
from app.game.roles import Role
from app.game.state import GameConfig


def _setup_state(num_players: int = 6):
    """Helper to set up a game state."""
    engine = WerewolfEngine(GameConfig(num_players=num_players))
    state = engine.setup_game()
    return engine, state


def _player_with_role(state, role: Role):
    """Helper to find a player with a specific role."""
    return next(player for player in state.players if player.role == role)


def test_public_memory_visible_to_all() -> None:
    """Test that all players can see PublicMemory."""
    _, state = _setup_state()
    projector = ContextProjector()

    # Add some public information
    updater = MemoryUpdater()
    updater.update_on_speech(state, 1, "我怀疑P3是狼人", 1, "speech")
    updater.update_on_vote(state, 2, 3, "跟票", 1)

    # Check that all players can see public memory
    for player in state.players:
        obs = projector.project(state, player.id)
        assert obs.public.public_memory_view is not None
        assert len(obs.public.public_memory_view.speeches) == 1
        assert len(obs.public.public_memory_view.votes) == 1
        assert obs.public.public_memory_view.speeches[0].speaker_id == 1
        assert obs.public.public_memory_view.votes[0].voter_id == 2


def test_player_private_memory_isolated() -> None:
    """Test that P1 cannot read P2's private memory."""
    _, state = _setup_state()
    projector = ContextProjector()

    player1 = state.players[0]
    player2 = state.players[1]

    # Add private notes to player2's memory
    state.player_memories[player2.id].private_notes.append("我的秘密策略")
    state.player_memories[player2.id].suspected_players.append(player1.id)

    # Player1 observes - should only see their own private memory
    obs1 = projector.project(state, player1.id)
    assert obs1.private.private_memory_view is not None
    assert obs1.private.private_memory_view.player_id == player1.id
    assert "我的秘密策略" not in str(obs1.private.private_memory_view.private_notes)

    # Player2 observes - should see their own private memory
    obs2 = projector.project(state, player2.id)
    assert obs2.private.private_memory_view is not None
    assert obs2.private.private_memory_view.player_id == player2.id
    assert "我的秘密策略" in obs2.private.private_memory_view.private_notes
    assert player1.id in obs2.private.private_memory_view.suspected_players


def test_wolf_team_memory_only_visible_to_wolves() -> None:
    """Test that only werewolves can see WolfTeamMemory."""
    _, state = _setup_state()
    projector = ContextProjector()

    # Find wolves and non-wolves
    wolves = [p for p in state.players if p.role == Role.WEREWOLF]
    non_wolves = [p for p in state.players if p.role != Role.WEREWOLF]

    assert len(wolves) > 0, "Test requires at least one wolf"
    assert len(non_wolves) > 0, "Test requires at least one non-wolf"

    # Add wolf team information
    if state.wolf_team_memory_v2:
        state.wolf_team_memory_v2.preferred_kill_target = non_wolves[0].id
        state.wolf_team_memory_v2.night_discussion_history.append(
            {"speaker_id": wolves[0].id, "content": "我们刀P1", "day": 1, "round": 1}
        )

    # Wolves should see wolf team memory
    for wolf in wolves:
        obs = projector.project(state, wolf.id)
        assert obs.role_extras.team_memory_view is not None
        assert obs.role_extras.team_memory_view.preferred_kill_target == non_wolves[0].id
        assert len(obs.role_extras.team_memory_view.night_discussion_history) > 0

    # Non-wolves should NOT see wolf team memory
    for non_wolf in non_wolves:
        obs = projector.project(state, non_wolf.id)
        assert obs.role_extras.team_memory_view is None
        assert obs.role_extras.wolf_teammates == []


def test_public_expression_cannot_access_private_memory() -> None:
    """Test that public observation does not contain private memory fields."""
    _, state = _setup_state()
    projector = ContextProjector()

    wolf = _player_with_role(state, Role.WEREWOLF)

    # Add private information
    state.player_memories[wolf.id].private_notes.append("我的狼队策略")
    if state.wolf_team_memory_v2:
        state.wolf_team_memory_v2.preferred_kill_target = 1
        state.wolf_team_memory_v2.daytime_vote_plan = {"target": 2, "reason": "协调票型"}

    obs = projector.project(state, wolf.id)

    # Public observation should not contain private fields
    public_dict = obs.public.model_dump()
    public_json = json.dumps(public_dict)

    # These should NOT appear in public observation
    assert "private_memory" not in public_json
    assert "wolf_team_memory_v2" not in public_json
    assert "preferred_kill_target" not in public_json
    assert "daytime_vote_plan" not in public_json
    assert "我的狼队策略" not in public_json

    # Public memory view should be present but only contain public info
    assert obs.public.public_memory_view is not None
    assert isinstance(obs.public.public_memory_view, PublicMemory)


def test_seer_check_stays_private_until_claimed() -> None:
    """Test that seer check results stay private until publicly claimed."""
    engine, state = _setup_state()
    projector = ContextProjector()
    updater = MemoryUpdater()

    seer = _player_with_role(state, Role.SEER)
    target = next(p for p in state.players if p.id != seer.id)

    # Seer checks a player (private action)
    updater.update_on_seer_check(state, seer.id, target.id, "good", 1)

    # Check should be in seer's private memory
    seer_obs = projector.project(state, seer.id)
    assert seer_obs.private.private_memory_view is not None
    check_history = seer_obs.private.private_memory_view.role_specific.get("seer_check_history", [])
    assert len(check_history) == 1
    assert check_history[0]["target_id"] == target.id
    assert check_history[0]["revealed"] is False

    # Check should NOT be in public memory
    assert len(state.public_memory.revealed_claims) == 0

    # Other players should not see the check
    other = next(p for p in state.players if p.id != seer.id and p.role != Role.WEREWOLF)
    other_obs = projector.project(state, other.id)
    assert other_obs.private.private_memory_view is not None
    other_check_history = other_obs.private.private_memory_view.role_specific.get("seer_check_history", [])
    assert len(other_check_history) == 0

    # Now seer publicly claims the result
    updater.update_on_seer_claim(state, seer.id, target.id, "good", 1)

    # Now it should be in public memory
    assert len(state.public_memory.revealed_claims) == 1
    claim = state.public_memory.revealed_claims[0]
    assert claim.player_id == seer.id
    assert claim.claim_type == "seer_result"
    assert claim.related_player_id == target.id

    # And marked as revealed in seer's private memory
    seer_obs = projector.project(state, seer.id)
    check_history = seer_obs.private.private_memory_view.role_specific.get("seer_check_history", [])
    assert check_history[0]["revealed"] is True


def test_witch_potion_state_never_public_by_default() -> None:
    """Test that witch potion usage is not in PublicMemory by default."""
    _, state = _setup_state()
    projector = ContextProjector()
    updater = MemoryUpdater()

    witch = _player_with_role(state, Role.WITCH)
    target = next(p for p in state.players if p.id != witch.id)

    # Witch uses antidote (private action)
    updater.update_on_witch_action(state, witch.id, "antidote", target.id, 1)

    # Should be in witch's private memory
    witch_obs = projector.project(state, witch.id)
    assert witch_obs.private.private_memory_view is not None
    potion_state = witch_obs.private.private_memory_view.role_specific.get("witch_potion_state", {})
    assert potion_state["antidote_used"] is True
    assert potion_state["antidote_target"] == target.id

    # Should NOT be in public memory
    public_json = json.dumps(state.public_memory.model_dump())
    assert "antidote" not in public_json
    assert "witch_potion_state" not in public_json

    # Other players should not see witch's potion state
    other = next(p for p in state.players if p.id != witch.id)
    other_obs = projector.project(state, other.id)
    assert other_obs.private.private_memory_view is not None
    other_potion = other_obs.private.private_memory_view.role_specific.get("witch_potion_state")
    assert other_potion is None or other_potion == {}


def test_wolf_night_discussion_never_public() -> None:
    """Test that wolf night discussions only go to WolfTeamMemory."""
    _, state = _setup_state()
    projector = ContextProjector()
    updater = MemoryUpdater()

    wolves = [p for p in state.players if p.role == Role.WEREWOLF]
    assert len(wolves) > 0

    # Wolves discuss at night
    updater.update_on_wolf_discussion(state, wolves[0].id, "我们刀P1吧", 1, 1)

    # Should be in wolf team memory
    assert state.wolf_team_memory_v2 is not None
    assert len(state.wolf_team_memory_v2.night_discussion_history) == 1
    assert state.wolf_team_memory_v2.night_discussion_history[0]["content"] == "我们刀P1吧"

    # Should NOT be in public memory
    public_json = json.dumps(state.public_memory.model_dump())
    assert "我们刀P1吧" not in public_json
    assert len(state.public_memory.speeches) == 0

    # Non-wolves should not see it
    non_wolf = next(p for p in state.players if p.role != Role.WEREWOLF)
    non_wolf_obs = projector.project(state, non_wolf.id)
    assert non_wolf_obs.role_extras.team_memory_view is None


def test_memory_serialization() -> None:
    """Test that all memory types can be serialized and deserialized."""
    _, state = _setup_state()

    # Test PublicMemory serialization
    public_dict = state.public_memory.model_dump()
    public_json = json.dumps(public_dict)
    restored_public = PublicMemory.model_validate_json(public_json)
    assert restored_public.speeches == state.public_memory.speeches

    # Test PlayerPrivateMemory serialization
    player = state.players[0]
    private_dict = state.player_memories[player.id].model_dump()
    private_json = json.dumps(private_dict)
    restored_private = PlayerPrivateMemory.model_validate_json(private_json)
    assert restored_private.player_id == player.id
    assert restored_private.role == player.role.value

    # Test WolfTeamMemory serialization
    if state.wolf_team_memory_v2:
        wolf_dict = state.wolf_team_memory_v2.model_dump()
        wolf_json = json.dumps(wolf_dict)
        restored_wolf = WolfTeamMemory.model_validate_json(wolf_json)
        assert restored_wolf.wolf_ids == state.wolf_team_memory_v2.wolf_ids


def test_public_safety_guard_blocks_private_leaks() -> None:
    """Test that PublicSafetyGuard blocks private information leaks."""
    guard = PublicSafetyGuard()

    # Test wolf team leaks
    leak_texts = [
        "我是狼人，队友是P2",
        "我们狼队商量好了刀P3",
        "根据team_plan我们要投P4",
        "昨晚我们刀了P5",
        "我的队友建议投P6",
        "狼队协调票型",
        "我们要保持好人伪装",
    ]

    for text in leak_texts:
        sanitized, was_blocked, patterns = guard.sanitize_public_text(
            text,
            actor_role=Role.WEREWOLF,
            action_type="speech",
            field="speech",
        )
        assert was_blocked, f"Should block: {text}"
        assert len(patterns) > 0, f"Should detect patterns in: {text}"
        assert text != sanitized, f"Should replace: {text}"

    # Test witch potion leaks
    witch_leaks = [
        "我救了P1",
        "我毒了P2",
        "解药已用",
        "我知道刀口是P3",
    ]

    for text in witch_leaks:
        sanitized, was_blocked, patterns = guard.sanitize_public_text(
            text,
            actor_role=Role.WITCH,
            action_type="speech",
            field="speech",
        )
        assert was_blocked, f"Should block: {text}"

    # Test seer private check leaks
    seer_leaks = [
        "我查验P1是好人但未公开",
        "私下验人结果",
        "我验出P2是狼但没说",
    ]

    for text in seer_leaks:
        sanitized, was_blocked, patterns = guard.sanitize_public_text(
            text,
            actor_role=Role.SEER,
            action_type="speech",
            field="speech",
        )
        assert was_blocked, f"Should block: {text}"

    # Test that normal speech is not blocked
    normal_texts = [
        "我怀疑P3是狼人",
        "根据公开发言，P4很可疑",
        "我投P5",
        "昨天的票型很奇怪",
    ]

    for text in normal_texts:
        sanitized, was_blocked, patterns = guard.sanitize_public_text(
            text,
            actor_role=Role.VILLAGER,
            action_type="speech",
            field="speech",
        )
        assert not was_blocked, f"Should NOT block: {text}"
        assert sanitized == text, f"Should not modify: {text}"


def test_memory_updater_extracts_suspicions() -> None:
    """Test that MemoryUpdater correctly extracts suspicion relationships."""
    _, state = _setup_state()
    updater = MemoryUpdater()

    # Add speech with suspicions
    updater.update_on_speech(state, 1, "我怀疑P3是狼人，P5也很可疑", 1, "speech")

    # Should extract suspicion notes
    assert len(state.public_memory.suspicion_notes) > 0
    suspicions = [s for s in state.public_memory.suspicion_notes if s.source_player_id == 1]
    assert len(suspicions) >= 2

    target_ids = [s.target_player_id for s in suspicions]
    assert 3 in target_ids
    assert 5 in target_ids


def test_wolf_team_memory_initialization() -> None:
    """Test that wolf team memory is correctly initialized with wolf IDs."""
    _, state = _setup_state()

    wolves = [p for p in state.players if p.role == Role.WEREWOLF]
    wolf_ids = [p.id for p in wolves]

    assert state.wolf_team_memory_v2 is not None
    assert set(state.wolf_team_memory_v2.wolf_ids) == set(wolf_ids)


def test_player_private_memory_initialization() -> None:
    """Test that each player has correctly initialized private memory."""
    _, state = _setup_state()

    for player in state.players:
        assert player.id in state.player_memories
        memory = state.player_memories[player.id]
        assert memory.player_id == player.id
        assert memory.role == player.role.value
        assert memory.camp == player.faction.value

        # Check role-specific initialization
        if player.role == Role.SEER:
            assert "seer_check_history" in memory.role_specific
            assert memory.role_specific["seer_check_history"] == []
        elif player.role == Role.WITCH:
            assert "witch_potion_state" in memory.role_specific
            potion_state = memory.role_specific["witch_potion_state"]
            assert potion_state["antidote_used"] is False
            assert potion_state["poison_used"] is False
        elif player.role == Role.HUNTER:
            assert "hunter_shot_state" in memory.role_specific
        elif player.role == Role.WEREWOLF:
            assert "disguise_strategy" in memory.role_specific
            assert "suspected_power_roles" in memory.role_specific
