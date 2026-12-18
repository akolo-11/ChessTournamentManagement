"""Shared fixtures. DATABASE_URL must be set before importing app modules."""
import os

os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("SECRET_KEY", "test-only-secret-key-not-for-production")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def tournament_factory(db_session):
    from datetime import date
    from app import crud, schemas

    def create(*, players=0, rounds=2, max_players=None, tournament_type="swiss"):
        tournament = crud.create_tournament(
            db_session,
            schemas.TournamentCreate(
                name="Test Open",
                type=tournament_type,
                start_date=date(2026, 12, 17),
                time_control=schemas.TimeControl(base_minutes=10, increment_seconds=5),
                location="Zürich",
                total_rounds=rounds,
                max_players=max_players,
            ),
        )
        # Reload relationships after creation so the fixture reflects persisted data.
        tournament = crud.get_tournament(db_session, tournament.id)
        for i in range(players):
            crud.add_player(
                db_session,
                tournament,
                schemas.PlayerCreate(name=f"Player {i + 1}", rating=1800 - i * 100, federation="SUI"),
            )
        return crud.get_tournament(db_session, tournament.id)

    return create
