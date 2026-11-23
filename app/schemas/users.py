from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from .accounts import AccountPydantic


class UserPydantic(BaseModel):
    model_config = ConfigDict(
        from_attributes=True, arbitrary_types_allowed=True
    )  # замена orm_mode в v2
    id: int | None = None
    account_id: int
    username: str
    full_name: str
    is_active: bool
    is_admin: bool
    hashed_password: str | None = None
    password: str | None = None
    email: str | None
    account: AccountPydantic
