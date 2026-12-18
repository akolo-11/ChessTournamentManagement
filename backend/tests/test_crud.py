import pytest
from app import crud, schemas


def test_create_tournament_starts_in_registration(db_session, tournament_factory):
    tournament = tournament_factory()
    assert tournament.status == "registration"
    assert tournament.type == "swiss"
    assert tournament.tc_base_minutes == 10


def test_player_limit_is_enforced(db_session, tournament_factory):
    tournament = tournament_factory(players=2, max_players=2)
    with pytest.raises(ValueError, match="лимит"):
        crud.add_player(db_session, tournament, schemas.PlayerCreate(name="Extra player"))


def test_start_requires_at_least_two_players(db_session, tournament_factory):
    tournament = tournament_factory(players=1)
    with pytest.raises(ValueError, match="минимум 2"):
        crud.start_tournament(db_session, tournament)


def test_start_creates_first_round(db_session, tournament_factory):
    tournament = tournament_factory(players=4)
    started = crud.start_tournament(db_session, tournament)
    reloaded = crud.get_tournament(db_session, started.id)
    assert reloaded.status == "active"
    assert len(reloaded.rounds) == 1
    assert reloaded.rounds[0].number == 1
    assert reloaded.rounds[0].status == "in-progress"


def test_remove_player_rejects_wrong_tournament(db_session, tournament_factory):
    first = tournament_factory(players=1)
    second = tournament_factory(players=1)
    player_id = first.players[0].id
    assert crud.remove_player(db_session, second.id, player_id) is False
    assert db_session.get(type(first.players[0]), player_id) is not None


def test_update_result_is_scoped_to_tournament(db_session, tournament_factory):
    tournament = tournament_factory(players=2)
    crud.start_tournament(db_session, tournament)
    tournament = crud.get_tournament(db_session, tournament.id)
    round_ = crud.generate_round_pairings(db_session, tournament, 1)
    match = round_.matches[0]
    assert crud.update_result(db_session, "not-the-tournament", match.id, "1-0") is None
    updated = crud.update_result(db_session, tournament.id, match.id, "1-0")
    assert updated.result == "1-0"


def test_finish_round_requires_all_results(db_session, tournament_factory):
    tournament = tournament_factory(players=2, rounds=1)
    crud.start_tournament(db_session, tournament)
    tournament = crud.get_tournament(db_session, tournament.id)
    crud.generate_round_pairings(db_session, tournament, 1)
    with pytest.raises(ValueError, match="Не все результаты"):
        crud.finish_round(db_session, crud.get_tournament(db_session, tournament.id), 1)


def test_finish_round_advances_then_finishes_tournament(db_session, tournament_factory):
    tournament = tournament_factory(players=4, rounds=2)
    crud.start_tournament(db_session, tournament)

    for round_number in (1, 2):
        tournament = crud.get_tournament(db_session, tournament.id)
        round_ = crud.generate_round_pairings(db_session, tournament, round_number)
        for match in round_.matches:
            crud.update_result(db_session, tournament.id, match.id, "1-0")
        result = crud.finish_round(db_session, crud.get_tournament(db_session, tournament.id), round_number)
        if round_number == 1:
            assert result == {"next_round": 2, "tournament_finished": False}
        else:
            assert result == {"next_round": None, "tournament_finished": True}

    final = crud.get_tournament(db_session, tournament.id)
    assert final.status == "finished"
    assert [r.status for r in final.rounds] == ["completed", "completed"]


def test_pairings_cannot_be_generated_twice(db_session, tournament_factory):
    tournament = tournament_factory(players=2)
    crud.start_tournament(db_session, tournament)
    tournament = crud.get_tournament(db_session, tournament.id)
    crud.generate_round_pairings(db_session, tournament, 1)
    with pytest.raises(ValueError, match="уже созданы"):
        crud.generate_round_pairings(db_session, crud.get_tournament(db_session, tournament.id), 1)
