"""Shared response pieces. Every field name on the wire is snake_case."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

ORM = ConfigDict(from_attributes=True)


class ORMModel(BaseModel):
    model_config = ORM


class Timestamped(ORMModel):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime


class Message(BaseModel):
    detail: str
