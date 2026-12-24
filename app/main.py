from fastapi import FastAPI, HTTPException, Depends, Request
from pydantic import BaseModel
from typing import Literal, Annotated
from sqlalchemy.orm import Session

from app.api import predictions, auth, history
from app.ml.service import Predictor
from app.db.session import get_db
from app.db.repository import ping_db

app = FastAPI(
    title="Intraday Price Prediction",
    description="Electricity price prediction service",
    version="1.0.0"
)
app.state.predictor = Predictor()

app.include_router(predictions.router, tags=["Predictions"])
app.include_router(auth.router, tags=["Authorization"])
app.include_router(history.router, tags=["History"])

class HealthResponse(BaseModel):
    status: Literal["ok"]

@app.get("/health", response_model=HealthResponse, tags=["Health"], summary="Проверка сервиса", responses={503: {"description": "БД недоступна"}})
def health(request: Request, db: Annotated[Session, Depends(get_db)]) -> HealthResponse:

    if not ping_db(db):
        raise HTTPException(
            status_code=503,
            detail="БД недоступна"
        )

    return HealthResponse(status="ok")