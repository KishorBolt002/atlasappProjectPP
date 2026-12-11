"""Pydantic request/response schemas for Asset Viewer.

Only imports from pydantic, typing, datetime, enum, and the standard library.
"""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

NoteText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)
]


class NoteIn(BaseModel):
    text: NoteText


class NoteOut(BaseModel):
    id: int
    text: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HealthOut(BaseModel):
    status: str
