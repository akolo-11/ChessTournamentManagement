
from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import crud, models, security
from .database import get_db


def get_tournament_or_404(
    tournament_id: str,
    db: Session = Depends(get_db),
) -> models.Tournament:
    tournament = crud.get_tournament(db, tournament_id)

    if tournament is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Турнир не найден",
        )

    return tournament


# Reuse the single implementation from security.py.
get_current_user = security.get_current_user


def require_role(*roles: str):
    def checker(
        user: models.User = Depends(get_current_user),
    ) -> models.User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Недостаточно прав",
            )

        return user

    return checker


require_admin = require_role("admin")
require_judge = require_role("admin", "judge")


def require_tournament_access(
    tournament_id: str,
    tournament: models.Tournament = Depends(get_tournament_or_404),
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> models.User:
    """
    Allow administrators and judges assigned to this tournament.
    The tournament dependency also ensures it exists.
    """
    if user.role == "admin":
        return user

    if user.role != "judge":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Недостаточно прав",
        )

    assignment_exists = db.scalar(
        select(models.TournamentJudge.user_id).where(
            models.TournamentJudge.tournament_id == tournament_id,
            models.TournamentJudge.user_id == user.id,
        )
    )

    if assignment_exists is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Вы не назначены судьёй этого турнира",
        )

    return user
