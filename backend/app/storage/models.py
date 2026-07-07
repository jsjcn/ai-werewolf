from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class GameModel(Base):
    __tablename__ = "games"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    status: Mapped[str] = mapped_column(String, index=True)
    config: Mapped[str] = mapped_column(Text)
    current_day: Mapped[int] = mapped_column(Integer)
    current_phase: Mapped[str] = mapped_column(String)
    winner: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class PlayerModel(Base):
    __tablename__ = "players"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    game_id: Mapped[str] = mapped_column(String, ForeignKey("games.id"), index=True)
    seat: Mapped[int] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String)
    role: Mapped[str] = mapped_column(String)
    faction: Mapped[str] = mapped_column(String)
    alive: Mapped[bool] = mapped_column(Boolean)
    is_human: Mapped[bool] = mapped_column(Boolean)
    strategy_version: Mapped[str] = mapped_column(String)


class EventModel(Base):
    __tablename__ = "events"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    game_id: Mapped[str] = mapped_column(String, ForeignKey("games.id"), index=True)
    day: Mapped[int] = mapped_column(Integer)
    phase: Mapped[str] = mapped_column(String)
    event_type: Mapped[str] = mapped_column(String)
    actor_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    target_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    payload: Mapped[str] = mapped_column(Text)
    public_payload: Mapped[str] = mapped_column(Text)
    private_payload: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class AgentTraceModel(Base):
    __tablename__ = "agent_traces"
    id: Mapped[str] = mapped_column(String, primary_key=True)
    game_id: Mapped[str] = mapped_column(String, index=True)
    player_id: Mapped[int] = mapped_column(Integer)
    day: Mapped[int] = mapped_column(Integer)
    phase: Mapped[str] = mapped_column(String)
    observation_json: Mapped[str] = mapped_column(Text)
    prompt_summary: Mapped[str] = mapped_column(Text)
    raw_model_output: Mapped[str] = mapped_column(Text)
    parsed_action: Mapped[str] = mapped_column(Text)
    repair_count: Mapped[int] = mapped_column(Integer)
    legality_result: Mapped[str] = mapped_column(Text)
    fallback_used: Mapped[bool] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class StrategyVersionModel(Base):
    __tablename__ = "strategy_versions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version_name: Mapped[str] = mapped_column(String, index=True)
    parent_version: Mapped[str | None] = mapped_column(String, nullable=True)
    role: Mapped[str] = mapped_column(String)
    config_json: Mapped[str] = mapped_column(Text)
    prompt_text: Mapped[str] = mapped_column(Text)
    metrics_json: Mapped[str] = mapped_column(Text)
    promoted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class EvaluationReportModel(Base):
    __tablename__ = "evaluation_reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    game_id: Mapped[str] = mapped_column(String, index=True)
    strategy_version: Mapped[str] = mapped_column(String)
    metrics_json: Mapped[str] = mapped_column(Text)
    markdown_report: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class LeaderboardEntryModel(Base):
    __tablename__ = "leaderboard_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    strategy_version: Mapped[str] = mapped_column(String)
    games_played: Mapped[int] = mapped_column(Integer)
    win_rate: Mapped[float] = mapped_column(Float)
    good_win_rate: Mapped[float] = mapped_column(Float)
    wolf_win_rate: Mapped[float] = mapped_column(Float)
    illegal_action_rate: Mapped[float] = mapped_column(Float)
    score: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))


class SelfEvaluationReportModel(Base):
    __tablename__ = "self_evaluation_reports"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    commit_hash: Mapped[str] = mapped_column(String)
    test_results_json: Mapped[str] = mapped_column(Text)
    checklist_json: Mapped[str] = mapped_column(Text)
    markdown_report: Mapped[str] = mapped_column(Text)
    overall_status: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))

