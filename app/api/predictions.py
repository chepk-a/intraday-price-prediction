from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class InfoResponse(BaseModel):
    description: str
    model: str
    model_version: str
    interval_minutes: int


@router.get("/info", response_model=InfoResponse)
def get_info():
    return InfoResponse(
        description="Intraday electricity price prediction",
        model="Ridge",
        model_version="ridge-ch3-v1",
        interval_minutes=15
    )