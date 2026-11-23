from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .short import UserShort


class AccountPydantic(BaseModel):
    model_config = ConfigDict(
        from_attributes=True, arbitrary_types_allowed=True
    )  # замена orm_mode в v2
    id: int | None = None
    name: str
    is_blocked_by_balance: bool
    is_blocked: bool
    users: list[UserShort] | None = None
