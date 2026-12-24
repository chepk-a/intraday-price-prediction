import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.db.repository import save_prediction
from app.db.session import get_db
from app.ml.schemas import ForecastInput, ForecastOutput, ServiceError, ServiceInfo
from app.ml.service import MODEL_VERSION
from app.auth.dependencies import get_current_user

router = APIRouter()
logger = logging.getLogger(__name__)

class InfoResponse(BaseModel):
    description: str
    model: str
    model_version: str
    interval_minutes: int

@router.get("/info",response_model=ServiceInfo, summary="Назначение сервиса и версия модели")
def info() -> ServiceInfo:
    return ServiceInfo(
        description="Прогноз средневзвешенной цены электроэнергии (QH WAP) в Венгрии",
        model="RobustScaler + Ridge (alpha=1000)",
        model_version=MODEL_VERSION,
        interval_minutes=15,
    )


@router.post(
    "/forward",
    dependencies=[Depends(get_current_user)],
    summary="Рассчитать и сохранить прогноз на один интервал",
    responses={
        401: {"description": "Необходима авторизация"}, 
        503: {"model": ServiceError, "description": "Модель или БД недоступна"}},
)
def forward(
    payload: ForecastInput, request: Request, db: Session = Depends(get_db)
) -> ForecastOutput:
    predictor = getattr(request.app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(503, "Модель недоступна")
    try:
        result = predictor.predict(payload)
    except (ValueError, RuntimeError, ArithmeticError, OSError) as exc:
        logger.exception("Ошибка расчёта прогноза")
        raise HTTPException(503, "Ошибка модели") from exc

    try:
        save_prediction(db, payload, result)
        db.commit()
    except SQLAlchemyError as exc:
        try:
            db.rollback()
        except SQLAlchemyError:
            logger.exception("Ошибка отката транзакции")
        raise HTTPException(503, "Ошибка записи в БД") from exc
    return result
