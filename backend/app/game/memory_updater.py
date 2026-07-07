"""
Memory updater for AI Werewolf game.

This module handles updating the three-layer memory system based on game events.
It ensures that information is correctly routed to public, private, or team memory
based on the nature of the event and visibility rules.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime

from .memory import (
    PublicDeathMemory,
    PublicSpeechMemory,
    PublicSuspicionNote,
    PublicVoteMemory,
    RevealedClaimMemory,
)
from .state import GameState


class MemoryUpdater:
    """
    Updates game memory based on events.

    Ensures strict information isolation:
    - Public events go to PublicMemory
    - Private events go to PlayerPrivateMemory
    - Wolf team events go to WolfTeamMemory
    """

    def update_on_speech(self, state: GameState, speaker_id: int, content: str, day: int, phase: str) -> None:
        """
        Update memory when a player makes a public speech.

        Args:
            state: Current game state
            speaker_id: ID of the speaking player
            content: Speech content
            day: Current day number
            phase: Current phase
        """
        # Add to public memory
        referenced_players = self._extract_player_references(content)
        speech_memory = PublicSpeechMemory(
            day=day,
            phase=phase,
            speaker_id=speaker_id,
            content=content,
            referenced_players=referenced_players,
            created_at=datetime.now(UTC).isoformat(),
        )
        state.public_memory.speeches.append(speech_memory)

        # Extract suspicion relationships from speech
        suspicions = self._extract_suspicions(content, speaker_id, day)
        state.public_memory.suspicion_notes.extend(suspicions)

        # Update player's own action history
        if speaker_id in state.player_memories:
            state.player_memories[speaker_id].action_history.append(
                {
                    "type": "speech",
                    "day": day,
                    "phase": phase,
                    "content": content,
                }
            )

    def update_on_vote(
        self, state: GameState, voter_id: int, target_id: int, reason: str | None, day: int
    ) -> None:
        """
        Update memory when a player casts a vote.

        Args:
            state: Current game state
            voter_id: ID of the voting player
            target_id: ID of the vote target
            reason: Reason for the vote (optional)
            day: Current day number
        """
        # Add to public memory
        vote_memory = PublicVoteMemory(
            day=day,
            voter_id=voter_id,
            target_id=target_id,
            reason=reason,
        )
        state.public_memory.votes.append(vote_memory)

        # Add suspicion note
        suspicion = PublicSuspicionNote(
            day=day,
            source_player_id=voter_id,
            target_player_id=target_id,
            reason=reason or "投票",
            score_delta=1.0,
        )
        state.public_memory.suspicion_notes.append(suspicion)

        # Update player's own action history
        if voter_id in state.player_memories:
            state.player_memories[voter_id].action_history.append(
                {
                    "type": "vote",
                    "day": day,
                    "target_id": target_id,
                    "reason": reason,
                }
            )

    def update_on_death(self, state: GameState, player_id: int, day: int, public_reason: str | None = None) -> None:
        """
        Update memory when a player dies.

        Args:
            state: Current game state
            player_id: ID of the dead player
            day: Day of death
            public_reason: Public reason for death (optional)
        """
        # Add to public memory
        death_memory = PublicDeathMemory(
            day=day,
            player_id=player_id,
            public_reason=public_reason,
        )
        state.public_memory.deaths.append(death_memory)

    def update_on_seer_check(
        self, state: GameState, seer_id: int, target_id: int, result: str, day: int
    ) -> None:
        """
        Update memory when seer checks a player.

        This is PRIVATE information and only goes to the seer's private memory.

        Args:
            state: Current game state
            seer_id: ID of the seer
            target_id: ID of the checked player
            result: Check result ("werewolf" or "good")
            day: Current day number
        """
        if seer_id not in state.player_memories:
            return

        seer_memory = state.player_memories[seer_id]
        if "seer_check_history" not in seer_memory.role_specific:
            seer_memory.role_specific["seer_check_history"] = []

        check_record = {
            "target_id": target_id,
            "result": result,
            "day": day,
            "revealed": False,
        }
        seer_memory.role_specific["seer_check_history"].append(check_record)
        seer_memory.skill_history.append(
            {
                "type": "seer_check",
                "day": day,
                "target_id": target_id,
                "result": result,
            }
        )

    def update_on_seer_claim(
        self, state: GameState, seer_id: int, target_id: int, claimed_result: str, day: int
    ) -> None:
        """
        Update memory when seer publicly claims a check result.

        This makes the private information public.

        Args:
            state: Current game state
            seer_id: ID of the claiming seer
            target_id: ID of the checked player
            claimed_result: Claimed result
            day: Current day number
        """
        # Add to public memory
        claim = RevealedClaimMemory(
            day=day,
            player_id=seer_id,
            claim_type="seer_result",
            claim_content=f"查验 P{target_id} 是 {claimed_result}",
            related_player_id=target_id,
        )
        state.public_memory.revealed_claims.append(claim)

        # Mark as revealed in seer's private memory
        if seer_id in state.player_memories:
            seer_memory = state.player_memories[seer_id]
            check_history = seer_memory.role_specific.get("seer_check_history", [])
            for check in check_history:
                if check["target_id"] == target_id:
                    check["revealed"] = True

    def update_on_witch_action(
        self,
        state: GameState,
        witch_id: int,
        action_type: str,
        target_id: int | None,
        day: int,
    ) -> None:
        """
        Update memory when witch uses a potion.

        This is PRIVATE information and only goes to the witch's private memory.

        Args:
            state: Current game state
            witch_id: ID of the witch
            action_type: "antidote" or "poison"
            target_id: Target player ID (None if not used)
            day: Current day number
        """
        if witch_id not in state.player_memories:
            return

        witch_memory = state.player_memories[witch_id]
        potion_state = witch_memory.role_specific.get("witch_potion_state", {})

        if action_type == "antidote":
            potion_state["antidote_used"] = True
            potion_state["antidote_target"] = target_id
            potion_state["antidote_day"] = day
        elif action_type == "poison":
            potion_state["poison_used"] = True
            potion_state["poison_target"] = target_id
            potion_state["poison_day"] = day

        witch_memory.role_specific["witch_potion_state"] = potion_state
        witch_memory.skill_history.append(
            {
                "type": f"witch_{action_type}",
                "day": day,
                "target_id": target_id,
            }
        )

    def update_on_wolf_discussion(
        self,
        state: GameState,
        speaker_id: int,
        content: str,
        day: int,
        round_num: int,
    ) -> None:
        """
        Update memory when wolves discuss during night phase.

        This goes to WolfTeamMemory only.

        Args:
            state: Current game state
            speaker_id: ID of the speaking wolf
            content: Discussion content
            day: Current day number
            round_num: Discussion round number
        """
        if not state.wolf_team_memory_v2:
            return

        discussion_record = {
            "speaker_id": speaker_id,
            "content": content,
            "day": day,
            "round": round_num,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        state.wolf_team_memory_v2.night_discussion_history.append(discussion_record)

    def update_on_wolf_kill_decision(
        self,
        state: GameState,
        target_id: int,
        day: int,
    ) -> None:
        """
        Update memory when wolves decide on a kill target.

        This goes to WolfTeamMemory only.

        Args:
            state: Current game state
            target_id: ID of the kill target
            day: Current day number
        """
        if not state.wolf_team_memory_v2:
            return

        state.wolf_team_memory_v2.preferred_kill_target = target_id
        if target_id not in state.wolf_team_memory_v2.previous_kill_targets:
            state.wolf_team_memory_v2.previous_kill_targets.append(target_id)

    def update_wolf_vote_plan(
        self,
        state: GameState,
        vote_plan: dict,
        day: int,
    ) -> None:
        """
        Update wolf team's daytime vote plan.

        This goes to WolfTeamMemory only and must NOT appear in public expressions.

        Args:
            state: Current game state
            vote_plan: Vote coordination plan
            day: Current day number
        """
        if not state.wolf_team_memory_v2:
            return

        state.wolf_team_memory_v2.daytime_vote_plan = {
            "day": day,
            "plan": vote_plan,
            "created_at": datetime.now(UTC).isoformat(),
        }

    def _extract_player_references(self, text: str) -> list[int]:
        """Extract player ID references from text (e.g., P1, P2)."""
        pattern = r"P(\d+)"
        matches = re.findall(pattern, text)
        return [int(m) for m in matches]

    def _extract_suspicions(self, text: str, speaker_id: int, day: int) -> list[PublicSuspicionNote]:
        """
        Extract suspicion relationships from speech text.

        Looks for patterns like "我怀疑P3", "P5很可疑" etc.
        """
        suspicions = []
        seen_targets = set()  # Avoid duplicates

        suspicion_patterns = [
            (r"怀疑\s*P(\d+)", "怀疑"),
            (r"P(\d+)\s*(?:很|非常|也很)?可疑", "可疑"),
            (r"P(\d+)\s*(?:是|可能是)狼", "疑似狼人"),
            (r"投\s*P(\d+)", "投票意向"),
        ]

        for pattern, reason_template in suspicion_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                target_id = int(match)
                if target_id != speaker_id and target_id not in seen_targets:
                    suspicion = PublicSuspicionNote(
                        day=day,
                        source_player_id=speaker_id,
                        target_player_id=target_id,
                        reason=reason_template,
                        score_delta=0.5,
                    )
                    suspicions.append(suspicion)
                    seen_targets.add(target_id)

        return suspicions
