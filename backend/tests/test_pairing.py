import pytest
from app import crud
from app.pairing import generate_pairings


def test_even_number_of_players_pairs_everyone_once(tournament_factory, db_session):
    tournament = tournament_factory(players=6)
    pairings = generate_pairings(tournament, 1)
    assert len(pairings) == 3
    player_ids = [m.white_player_id for m in pairings] + [m.black_player_id for m in pairings]
    assert len(player_ids) == 6
    assert len(set(player_ids)) == 6
    assert all(m.result == "*" for m in pairings)


def test_odd_number_of_players_assigns_one_bye(tournament_factory):
    tournament = tournament_factory(players=5)
    pairings = generate_pairings(tournament, 1)
    byes = [m for m in pairings if m.result == "bye"]
    games = [m for m in pairings if m.result != "bye"]
    assert len(byes) == 1
    assert byes[0].black_player_id is None
    assert len(games) == 2


def test_inactive_players_are_not_paired(tournament_factory, db_session):
    tournament = tournament_factory(players=4)
    tournament.players[0].is_active = False
    db_session.commit()
    pairings = generate_pairings(tournament, 1)
    used = ({m.white_player_id for m in pairings} | {m.black_player_id for m in pairings}) - {None}
    assert tournament.players[0].id not in used
    assert len(used) == 3  # all three active players are paired or receive a bye


def test_pairing_requires_two_active_players(tournament_factory, db_session):
    tournament = tournament_factory(players=2)
    for player in tournament.players:
        player.is_active = False
    db_session.commit()
    with pytest.raises(ValueError, match="минимум 2"):
        generate_pairings(tournament, 1)
