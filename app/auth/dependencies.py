from typing import Annotated
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import ValidationError
from app.auth.schemas import TokenPayload
from app.auth.security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/token")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> TokenPayload:
    try:
        return decode_access_token(token)
    except (jwt.InvalidTokenError, ValidationError):
        raise HTTPException(
        status_code=401,
        detail="Неверные данные",
        headers={"WWW-Authenticate": "Bearer"}
    )


def require_admin(user: Annotated[TokenPayload, Depends(get_current_user)]) -> TokenPayload:
    
    if not user.is_admin:
        raise HTTPException(
        status_code=403,
        detail="Нужны права администратора"
    )
    return user