from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import models, schemas, security
from ..database import get_db
from ..dependencies import get_current_user, require_admin

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=schemas.UserOut,
    status_code=status.HTTP_201_CREATED,
)
def register(
    data: schemas.UserRegister,
    db: Session = Depends(get_db),
):
    try:
        # PostgreSQL transaction-level lock.
        # Prevents concurrent requests from both becoming the first user.
        db.execute(text("SELECT pg_advisory_xact_lock(74201931)"))

        exists = db.scalar(
            select(models.User.id).where(
                models.User.username == data.username
            )
        )
        if exists is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Имя пользователя занято",
            )

        is_first = db.scalar(
            select(models.User.id).limit(1)
        ) is None

        user = models.User(
            id=str(uuid4()),
            username=data.username,
            password_hash=security.hash_password(data.password),
            role="admin" if is_first else "viewer",
        )

        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    except HTTPException:
        db.rollback()
        raise
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя пользователя занято",
        )
    except Exception:
        db.rollback()
        raise


@router.post("/login", response_model=schemas.TokenPair)
def login(
    data: schemas.UserRegister,
    db: Session = Depends(get_db),
):
    user = db.scalar(
        select(models.User).where(
            models.User.username == data.username
        )
    )

    if user is None or not security.verify_password(
        data.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учётные данные",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Учётная запись заблокирована",
        )

    return schemas.TokenPair(
        access_token=security.create_access_token(user),
        refresh_token=security.create_refresh_token(db, user),
    )


@router.post("/refresh", response_model=schemas.TokenPair)
def refresh(
    data: schemas.RefreshRequest,
    db: Session = Depends(get_db),
):
    user = security.consume_refresh_token(
        db,
        data.refresh_token,
    )

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh-токен недействителен",
        )

    return schemas.TokenPair(
        access_token=security.create_access_token(user),
        refresh_token=security.create_refresh_token(db, user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    security.revoke_all_refresh_tokens(db, user.id)


@router.get("/me", response_model=schemas.UserOut)
def me(
    user: models.User = Depends(get_current_user),
):
    return user


@router.post(
    "/judges",
    response_model=schemas.UserOut,
    status_code=status.HTTP_201_CREATED,
)
def create_judge(
    data: schemas.UserCreateJudge,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    exists = db.scalar(
        select(models.User.id).where(
            models.User.username == data.username
        )
    )

    if exists is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя пользователя занято",
        )

    user = models.User(
        id=str(uuid4()),
        username=data.username,
        password_hash=security.hash_password(data.password),
        role="judge",
        full_name=data.full_name,
        organization=data.organization,
    )

    try:
        db.add(user)
        db.commit()
        db.refresh(user)
        return user

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя пользователя занято",
        )
    except Exception:
        db.rollback()
        raise

@router.get(
    "/judges",
    response_model=list[schemas.UserOut],
)
def list_judges(
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    return db.scalars(
        select(models.User)
        .where(models.User.role == "judge")
        .order_by(models.User.username)
    ).all()