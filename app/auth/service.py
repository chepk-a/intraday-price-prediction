import os
from pwdlib import PasswordHash
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from app.db.models import User
from app.db.repository import create_user, get_user_by_username
from app.auth.security import hash_password, verify_password

def authenticate_user(db: Session, username: str, password:str) -> User | None:
    user = get_user_by_username(db, username)
    if user is None: 
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def register_user(db: Session, username: str, password:str) -> User:    
    try:
        user = get_user_by_username(db, username)
        if user is not None: 
            raise ValueError("Данный пользователь уже создан")
        password_hash = hash_password(password)
        user = create_user(db, username, password_hash)
        db.commit()
        return user
        
    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Ошибка базы данных") from exc
    except SQLAlchemyError:
        db.rollback()
        raise

    

