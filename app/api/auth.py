from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError
from app.auth.schemas import Token, UserCreate, UserResponse
from app.auth.service import authenticate_user, register_user
from app.auth.security import create_access_token
from app.db.session import get_db

router = APIRouter()

@router.post(
    "/token",
    response_model=Token,
    summary="Авторизация пользователя",
    description="Проверка логина и пароля - выдает JWT",
    responses={401: {"description": "Неверный логин или пароль"}, 503:{"description": "БД недоступна"}})
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: Annotated[Session, Depends(get_db)]) -> Token:
    try:
        user = authenticate_user(db, form_data.username, form_data.password)
    
    except SQLAlchemyError as error:
        db.rollback()
        raise HTTPException(status_code=503,detail="База данных недоступна") from error
    if user is None:
        raise HTTPException(
        status_code=401,
        detail="Неверные данные",
        headers={"WWW-Authenticate": "Bearer"}
    )
    token = create_access_token(user.id, user.is_admin)
    return Token(access_token=token)

@router.post("/register",
    response_model=UserResponse,
    status_code=201,
    summary="Регистрация пользователя",
    responses={409: {"description": "Пользователь уже существует"},503: {"description": "Ошибка записи в базу данных"}})
def register(data: UserCreate, db: Annotated[Session, Depends(get_db)]) -> UserResponse:
    try:
        user = register_user(db, data.username, data.password)
    except ValueError as error:
        raise HTTPException(
        status_code=409,
        detail=str(error),
    ) from error

    except SQLAlchemyError as error:
        raise HTTPException(
        status_code=503,
        detail="Ошибка записи",
    ) from error
    return UserResponse(id=user.id, username=user.username)
