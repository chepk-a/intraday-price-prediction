import os
from collections.abc import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL
from sqlalchemy.orm import Session, sessionmaker, DeclarativeBase

load_dotenv()  # загружает переменные из нашего файла .env

# Формируем адрес подключения к постгре
DATABASE_URL = URL.create(
    drivername="postgresql+psycopg",
    username=os.environ["POSTGRES_USER"],
    password=os.environ["POSTGRES_PASSWORD"],
    host=os.environ["POSTGRES_HOST"],
    port=int(os.environ["POSTGRES_PORT"]),
    database=os.environ["POSTGRES_DB"],
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(bind=engine)

class Base(DeclarativeBase):
    pass

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()