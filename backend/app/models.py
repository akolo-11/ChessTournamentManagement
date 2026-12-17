from __future__ import annotations

from datetime import date, time, datetime

from sqlalchemy import (
    String, Integer, Boolean, Date, Time, DateTime, ForeignKey, Enum as SAEnum, UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Tournament(Base):
    __tablename__ = "tournaments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)          # swiss | round-robin
    status: Mapped[str] = mapped_column(String(20), default="draft")        # draft | registration | active | finished
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    start_time: Mapped[time | None] = mapped_column(Time)
    location: Mapped[str] = mapped_column(String(200), default="")
    total_rounds: Mapped[int] = mapped_column(Integer, nullable=False)
    max_players: Mapped[int | None] = mapped_column(Integer)
    use_rating: Mapped[bool] = mapped_column(Boolean, default=True)

    judge_assignments: Mapped[list["TournamentJudge"]] = relationship(
    back_populates="tournament",
    cascade="all, delete-orphan",
)

    tc_base_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    tc_increment_seconds: Mapped[int] = mapped_column(Integer, default=0)
    tc_label: Mapped[str | None] = mapped_column(String(50))

    players: Mapped[list[Player]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan",
    )
    rounds: Mapped[list[Round]] = relationship(
        back_populates="tournament", cascade="all, delete-orphan",
        order_by="Round.number",
    )
    registration_url: Mapped[str | None] = mapped_column(String(500))


class Player(Base):
    __tablename__ = "players"

    __table_args__ = (
        UniqueConstraint(
            "tournament_id",
            "fide_id",
            name="uq_player_tournament_fide_id",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True)

    tournament_id: Mapped[str] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Identity snapshot at registration
    fide_id: Mapped[int | None] = mapped_column(Integer)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    federation: Mapped[str | None] = mapped_column(String(3))

    # Rating retrieved at registration, not a live value
    rating: Mapped[int | None] = mapped_column(Integer)
    rating_type: Mapped[str] = mapped_column(
        String(10), default="standard", nullable=False
    )
    fide_profile_url: Mapped[str | None] = mapped_column(String(500))
    rating_fetched_at: Mapped[datetime | None] = mapped_column(DateTime)

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    tournament: Mapped["Tournament"] = relationship(
        back_populates="players"
    )


class Round(Base):
    __tablename__ = "rounds"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tournament_id: Mapped[str] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    number: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")
    announced_at: Mapped[datetime | None] = mapped_column(DateTime)

    tournament: Mapped[Tournament] = relationship(back_populates="rounds")
    matches: Mapped[list[Match]] = relationship(
        back_populates="round", cascade="all, delete-orphan",
    )


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    round_id: Mapped[str] = mapped_column(
        ForeignKey("rounds.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    board_number: Mapped[int] = mapped_column(Integer, nullable=False)
    white_player_id: Mapped[str] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), nullable=False,
    )
    black_player_id: Mapped[str | None] = mapped_column(
        ForeignKey("players.id", ondelete="SET NULL"),
    )
    result: Mapped[str] = mapped_column(String(10), default="*")

    round: Mapped[Round] = relationship(back_populates="matches")

class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="viewer")  # judge | admin

    full_name: Mapped[str | None] = mapped_column(String(100))
    organization: Mapped[str | None] = mapped_column(String(100))

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    judge_assignments: Mapped[list["TournamentJudge"]] = relationship(
    back_populates="user",
    cascade="all, delete-orphan",
)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped[User] = relationship()


class TournamentJudge(Base):
    __tablename__ = "tournament_judges"

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tournament_id: Mapped[str] = mapped_column(
        ForeignKey("tournaments.id", ondelete="CASCADE"),
        primary_key=True,
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="judge_assignments")
    tournament: Mapped["Tournament"] = relationship(
        back_populates="judge_assignments"
    )
