from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Response, status
from sqlalchemy.orm import Session

from app.dependencies.database import get_db
from app.schemas.user import UserCreate, UserRead, UserUpdate
from app.services import user_service


router = APIRouter(prefix="/users", tags=["users"])
DatabaseSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, db: DatabaseSession) -> UserRead:
    try:
        return user_service.create_user(db, payload)
    except user_service.UserConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("", response_model=list[UserRead])
def list_users(db: DatabaseSession) -> list[UserRead]:
    return user_service.list_users(db)


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: Annotated[int, Path(gt=0)], db: DatabaseSession) -> UserRead:
    try:
        return user_service.get_user(db, user_id)
    except user_service.UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc


@router.put("/{user_id}", response_model=UserRead)
def update_user(
    user_id: Annotated[int, Path(gt=0)], payload: UserUpdate, db: DatabaseSession
) -> UserRead:
    try:
        return user_service.update_user(db, user_id, payload)
    except user_service.UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except user_service.UserConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: Annotated[int, Path(gt=0)], db: DatabaseSession) -> Response:
    try:
        user_service.delete_user(db, user_id)
    except user_service.UserNotFoundError as exc:
        raise HTTPException(status_code=404, detail="User not found") from exc
    except user_service.UserDeleteConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
