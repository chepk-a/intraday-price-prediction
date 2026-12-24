from typing import TYPE_CHECKING
from sqlalchemy import select, delete, func, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.db.models import Prediction, User
from app.db.schemas import HistoryItem, HistoryFilters, HistoryPage

if TYPE_CHECKING:
    from app.ml.schemas import ForecastInput, ForecastOutput

def _to_history_item(record: Prediction) -> HistoryItem:
    return HistoryItem(
        id=record.id,
        created_at=record.created_at,
        timestamp=record.forecast_at,
        prediction=record.prediction,
        model_version=record.model_version,
    )

def save_prediction(
    db: Session,
    payload: "ForecastInput",
    result: "ForecastOutput",
) -> HistoryItem:
    record = Prediction(
        forecast_at=payload.timestamp,
        input_data=payload.model_dump(mode="json"),
        prediction=result.prediction,
        model_version=result.model_version,
    )
    db.add(record)
    db.flush()
    return _to_history_item(record)

def list_history(
    db: Session,
    filters: HistoryFilters,
) -> HistoryPage:
    stmt = select(Prediction)
    count_stmt = select(func.count()).select_from(Prediction)

    if filters.from_ts is not None:
        condition = Prediction.forecast_at >= filters.from_ts

        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    if filters.to_ts is not None:
        condition = Prediction.forecast_at < filters.to_ts

        stmt = stmt.where(condition)
        count_stmt = count_stmt.where(condition)

    total = db.execute(count_stmt).scalar_one()

    stmt = (
        stmt
        .order_by(
            Prediction.created_at.desc(),
            Prediction.id.desc(),
        )
        .limit(filters.limit)
        .offset(filters.offset)
    )
    records = db.scalars(stmt).all()
    return HistoryPage(
        items=[_to_history_item(record) for record in records],
        total=total,
        limit=filters.limit,
        offset=filters.offset,
    )

def delete_history(db: Session) -> int:
    result = db.execute(delete(Prediction))
    return result.rowcount


def ping_db(db: Session) -> bool:
    try:
        db.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        db.rollback()
        return False

def create_user(
    db: Session,
    username: str,
    password_hash: str,
    is_admin: bool = False,) -> User:

    user = User(
        username=username,
        password_hash=password_hash,
        is_admin=is_admin,
    )
    db.add(user)
    db.flush()
    return user

def get_user_by_username(
    db: Session,
    username: str,
) -> User | None:

    stmt = select(User).where(
        User.username == username
    )

    return db.scalars(stmt).one_or_none()