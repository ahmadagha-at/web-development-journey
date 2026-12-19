from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ResponseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Document(ResponseModel):
    id: str
    filename: str
    pages: int = Field(ge=1)
    created_at: datetime


class Source(ResponseModel):
    document_id: str
    filename: str
    page: int = Field(ge=1)
    excerpt: str


class Turn(ResponseModel):
    id: str
    question: str
    answer: str
    sources: list[Source]
    created_at: datetime


class Health(ResponseModel):
    status: Literal["ok"]
    configured: bool
