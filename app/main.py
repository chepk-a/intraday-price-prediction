from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Literal
from app.api import predictions

app = FastAPI(
    title="Intraday Price Prediction",
    description="Electricity price prediction service",
    version="1.0.0"
)

app.include_router(predictions.router, tags=["Predictions"])

class HealthResponse(BaseModel):
    status: Literal["ok"]

@app.get("/health", response_model=HealthResponse, tags=["Health"])
def health():
    db_is_available = False

    if not db_is_available:
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return HealthResponse(status="ok")