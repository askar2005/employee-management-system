from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import User
from app.schemas.user import UserCreate, UserUpdate


_password_hasher = PasswordHash.recommended()


class UserNotFoundError(Exception):
    pass


class UserConflictError(Exception):
    pass


class UserDeleteConflictError(Exception):
    pass


def create_user(db: Session, payload: UserCreate) -> User:
    values = payload.model_dump(exclude={"password"})
    user = User(**values, password_hash=_password_hasher.hash(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise UserConflictError("A user with that email already exists") from exc
    db.refresh(user)
    return user


def list_users(db: Session) -> list[User]:
    return list(db.scalars(select(User).order_by(User.id)).all())


def get_user(db: Session, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise UserNotFoundError
    return user


def update_user(db: Session, user_id: int, payload: UserUpdate) -> User:
    user = get_user(db, user_id)
    values = payload.model_dump(exclude_unset=True)
    password = values.pop("password", None)
    if password is not None:
        user.password_hash = _password_hasher.hash(password)
    for field, value in values.items():
        setattr(user, field, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise UserConflictError("A user with that email already exists") from exc
    db.refresh(user)
    return user


def delete_user(db: Session, user_id: int) -> None:
    user = get_user(db, user_id)
    db.delete(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise UserDeleteConflictError(
            "User could not be deleted because related records prevent deletion"
        ) from exc
