import pytest
from pydantic import ValidationError
from app import schemas


def test_time_control_accepts_valid_values():
    value = schemas.TimeControl(base_minutes=90, increment_seconds=30, label="Rapid")
    assert value.base_minutes == 90
    assert value.increment_seconds == 30


@pytest.mark.parametrize("payload", [
    {"base_minutes": 0, "increment_seconds": 0},
    {"base_minutes": 301, "increment_seconds": 0},
    {"base_minutes": 10, "increment_seconds": -1},
])
def test_time_control_rejects_out_of_range_values(payload):
    with pytest.raises(ValidationError):
        schemas.TimeControl(**payload)


def test_tournament_create_rejects_invalid_round_count():
    with pytest.raises(ValidationError):
        schemas.TournamentCreate(
            name="Open", type="swiss", start_date="2026-12-17",
            time_control={"base_minutes": 10, "increment_seconds": 0},
            total_rounds=0,
        )


def test_tournament_create_preserves_unicode_names_and_location():
    data = schemas.TournamentCreate(
        name="Зимний шахматный турнир ♟",
        type="swiss", start_date="2026-12-17", location="Zürich 東京",
        time_control={"base_minutes": 10, "increment_seconds": 5}, total_rounds=5,
    )
    assert data.name == "Зимний шахматный турнир ♟"
    assert data.location == "Zürich 東京"
