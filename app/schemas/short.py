from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class UserShort(BaseModel):
    model_config = ConfigDict(
        from_attributes=True, arbitrary_types_allowed=True
    )  # замена orm_mode в v2
    id: int
    username: str
    full_name: str
