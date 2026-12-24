from pwdlib import PasswordHash
import os
import jwt
from datetime import datetime, timedelta, timezone
from app.auth.schemas import TokenPayload

pwd = PasswordHash.recommended()

def hash_password(password: str) -> str:
    return pwd.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return pwd.verify(password, password_hash)


def create_access_token(user_id: int, is_admin : bool) -> str:
    expires = datetime.now(timezone.utc) + timedelta(minutes=int(os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"]))
    claims = TokenPayload(sub=str(user_id), is_admin=is_admin, exp=expires)
    token = jwt.encode(claims.model_dump(), os.environ["JWT_SECRET_KEY"], algorithm= os.environ["JWT_ALGORITHM"])
    return token


def decode_access_token(token: str) -> TokenPayload:
    claims = jwt.decode(token, os.environ["JWT_SECRET_KEY"], algorithms=[os.environ["JWT_ALGORITHM"]], options={"require": ["sub","is_admin","exp"]})
    return TokenPayload.model_validate(claims)
