import uuid
from datetime import datetime
from typing import Optional

from app.schemas.card import CardResponse
from pydantic import BaseModel, ConfigDict, Field


class ListCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    list_name: str = Field(min_length=3)
    board_id: int


class ListUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    list_name: str = Field(min_length=3)
    board_id: int


class ListResponse(BaseModel):
    id: int
    uid: uuid.UUID
    board_id: int
    name: str
    created_at: datetime
    updated_at: Optional[datetime]
    # owned_cards: list[CardResponse] = []
    model_config = ConfigDict(from_attributes=True)
