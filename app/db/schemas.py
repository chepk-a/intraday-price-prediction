from datetime import datetime

from pydantic import BaseModel, AwareDatetime, Field

class HistoryItem(BaseModel):
    id: int
    created_at: datetime
    timestamp: datetime
    prediction: float
    model_version: str

class HistoryFilters(BaseModel):
    from_ts: AwareDatetime | None = None
    to_ts: AwareDatetime | None = None
    limit: int = Field(default=20, ge=1, le=100)
    offset: int = Field(default=0, ge=0)

class HistoryPage(BaseModel):
    items: list[HistoryItem]
    total: int
    limit: int
    offset: int

class HistoryDeleteResponse(BaseModel):
    deleted: int