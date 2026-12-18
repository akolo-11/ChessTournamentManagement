from __future__ import annotations

from datetime import date, time, datetime
from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


TournamentType = Literal["swiss", "round-robin"]
TournamentStatus = Literal["draft", "registration", "active", "finished"]
MatchResult = Literal["1-0", "0-1", "½-½", "*", "bye"]


# TimeControl
class TimeControl(BaseModel):
    base_minutes: int = Field(..., ge=1, le=300)
    increment_seconds: int = Field(0, ge=0, le=300)
    label: str | None = None


# Player
class PlayerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    fide_id: int | None = Field(None, gt=0)
    rating: int = Field(0, ge=0, le=4000)
    federation: str = Field("", max_length=10)


class PlayerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    fide_id: int | None
    rating: int
    federation: str
    is_active: bool


# Match
class MatchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    board_number: int
    white_player_id: str
    black_player_id: str | None
    result: MatchResult


class ResultUpdate(BaseModel):
    result: MatchResult


# Round
class RoundOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    number: int
    status: str
    announced_at: datetime | None
    matches: list[MatchOut] = Field(default_factory=list)


# Tournament
class TournamentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    type: TournamentType
    start_date: date
    end_date: date | None = None
    start_time: time | None = None
    time_control: TimeControl
    location: str = Field("", max_length=200)
    total_rounds: int = Field(..., ge=1, le=30)
    max_players: int | None = Field(None, ge=2)
    use_rating: bool = True
    registration_url: str | None = Field(None, max_length=500)


class TournamentListOut(BaseModel): # for listing
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    type: TournamentType
    status: TournamentStatus
    start_date: date
    end_date: date | None
    location: str
    total_rounds: int
    players_count: int = 0
    time_control: TimeControl
    registration_url: str | None = Field(None, max_length=500)
    judges: list[UserOut] = Field(default_factory=list)


class TournamentOut(BaseModel): # for full view
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    type: TournamentType
    status: TournamentStatus
    start_date: date
    end_date: date | None
    start_time: time | None
    location: str
    total_rounds: int
    max_players: int | None
    use_rating: bool
    time_control: TimeControl
    judges: list[UserOut] = Field(default_factory=list)
    players: list[PlayerOut] = []
    rounds: list[RoundOut] = []
    registration_url: str | None = Field(None, max_length=500)

# Users

class UserRegister(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    username: str
    role: str
    full_name: str | None
    organization: str | None
    is_active: bool


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str

class UserCreateJudge(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)
    organization: str = Field(..., min_length=2, max_length=100)

class TournamentAssignJudge(BaseModel):
    judge_id: str