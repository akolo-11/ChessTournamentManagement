
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import crud, models, schemas
from ..database import get_db
from ..dependencies import (
    get_tournament_or_404,
    require_admin,
    require_tournament_access,
)

router = APIRouter(prefix="/api/tournaments", tags=["tournaments"])


def _to_out(t: models.Tournament) -> schemas.TournamentOut:
    return schemas.TournamentOut(
        id=t.id,
        name=t.name,
        type=t.type,
        status=t.status,
        start_date=t.start_date,
        end_date=t.end_date,
        start_time=t.start_time,
        location=t.location,
        total_rounds=t.total_rounds,
        max_players=t.max_players,
        use_rating=t.use_rating,
        time_control=schemas.TimeControl(
            base_minutes=t.tc_base_minutes,
            increment_seconds=t.tc_increment_seconds,
            label=t.tc_label,
        ),
        players=[
            schemas.PlayerOut.model_validate(p)
            for p in t.players
        ],
        rounds=[
            schemas.RoundOut(
                id=r.id,
                number=r.number,
                status=r.status,
                announced_at=r.announced_at,
                matches=[
                    schemas.MatchOut.model_validate(m)
                    for m in r.matches
                ],
            )
            for r in t.rounds
        ],
        judges=[
            schemas.UserOut.model_validate(assignment.user)
            for assignment in t.judge_assignments
        ],
        registration_url=t.registration_url,
    )



@router.get("", response_model=list[schemas.TournamentListOut])
def list_tournaments(db: Session = Depends(get_db)):
    tournaments = crud.list_tournaments(db)

    return [
        schemas.TournamentListOut(
            id=t.id,
            name=t.name,
            type=t.type,
            status=t.status,
            start_date=t.start_date,
            end_date=t.end_date,
            location=t.location,
            total_rounds=t.total_rounds,
            players_count=len(t.players),
            time_control=schemas.TimeControl(
                base_minutes=t.tc_base_minutes,
                increment_seconds=t.tc_increment_seconds,
                label=t.tc_label,
            ),
            registration_url=t.registration_url,
            judges=[
                schemas.UserOut.model_validate(assignment.user)
                for assignment in t.judge_assignments
            ],
        )
        for t in tournaments
    ]


@router.get("/{tournament_id}", response_model=schemas.TournamentOut)
def get_tournament(
    tournament: models.Tournament = Depends(get_tournament_or_404),
):
    return _to_out(tournament)


@router.post(
    "",
    response_model=schemas.TournamentOut,
    status_code=status.HTTP_201_CREATED,
)
def create_tournament(
    data: schemas.TournamentCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    tournament = crud.create_tournament(db, data)
    return _to_out(tournament)


@router.delete(
    "/{tournament_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_tournament(
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    crud.delete_tournament(db, tournament.id)


@router.post(
    "/{tournament_id}/start",
    response_model=schemas.TournamentOut,
)
def start_tournament(
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_tournament_access),
):
    try:
        tournament = crud.start_tournament(db, tournament)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return _to_out(tournament)


@router.post("/{tournament_id}/rounds/{round_number}/finish")
def finish_round(
    round_number: int,
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_tournament_access),
):
    try:
        return crud.finish_round(db, tournament, round_number)
    except LookupError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/{tournament_id}/finish",
    response_model=schemas.TournamentOut,
)
def finish_tournament(
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_tournament_access),
):
    try:
        tournament = crud.finish_tournament(db, tournament)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    return _to_out(tournament)


@router.post(
    "/{tournament_id}/rounds/{round_number}/pairings",
    response_model=schemas.TournamentOut,
)
def generate_pairings_endpoint(
    round_number: int,
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_tournament_access),
):
    try:
        crud.generate_round_pairings(db, tournament, round_number)
    except LookupError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )

    db.refresh(tournament)
    return _to_out(tournament)


@router.post(
    "/{tournament_id}/assign-judge",
    response_model=schemas.TournamentOut,
)
def assign_judge(
    data: schemas.TournamentAssignJudge,
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    # Keep data.judge_id if that is still the field in your schema.
    judge = db.get(models.User, data.judge_id)

    if judge is None or judge.role != "judge":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Пользователь не является судьёй",
        )

    existing = db.get(
        models.TournamentJudge,
        (judge.id, tournament.id),
    )

    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Судья уже назначен на этот турнир",
        )

    assignment = models.TournamentJudge(
        user_id=judge.id,
        tournament_id=tournament.id,
    )

    try:
        db.add(assignment)
        db.commit()
        db.refresh(tournament)
    except Exception:
        db.rollback()
        raise

    return _to_out(tournament)


@router.delete(
    "/{tournament_id}/judges/{judge_id}",
    response_model=schemas.TournamentOut,
)
def unassign_judge(
    judge_id: str,
    tournament: models.Tournament = Depends(get_tournament_or_404),
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    assignment = db.get(
        models.TournamentJudge,
        (judge_id, tournament.id),
    )

    if assignment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Судья не назначен на этот турнир",
        )

    try:
        db.delete(assignment)
        db.commit()
        db.refresh(tournament)
    except Exception:
        db.rollback()
        raise

    return _to_out(tournament)
