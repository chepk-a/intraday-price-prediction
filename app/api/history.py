from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.db.schemas import (
    HistoryFilters,
    HistoryPage,
    HistoryDeleteResponse,
)
from app.db.repository import list_history, delete_history
from app.auth.dependencies import require_admin


router = APIRouter()


@router.get("/history", response_model=HistoryPage)
def get_history(
    filters: Annotated[HistoryFilters, Query()],
    db: Session = Depends(get_db),
) -> HistoryPage:

    if (
        filters.from_ts is not None
        and filters.to_ts is not None
        and filters.from_ts >= filters.to_ts
    ):
        raise HTTPException(
            status_code=400,
            detail="from_ts must be earlier than to_ts",
        )

    try:
        return list_history(db, filters)

    except SQLAlchemyError as exc:
        db.rollback()

        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from exc


@router.delete(
    "/history",
    response_model=HistoryDeleteResponse,
    dependencies=[Depends(require_admin)],
)
def clear_history(
    db: Session = Depends(get_db),
) -> HistoryDeleteResponse:

    try:
        deleted = delete_history(db)
        db.commit()

        return HistoryDeleteResponse(deleted=deleted)

    except SQLAlchemyError as exc:
        db.rollback()

        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from exc