from html import escape
from typing import ClassVar

from sqlalchemy import Boolean, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from starlette.requests import Request

from app.db import DbBase


class Account(DbBase):
    __tablename__ = "accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String, unique=True, index=True)

    users: Mapped[list["User"]] = relationship(
        back_populates="account", passive_deletes="all", lazy="noload"
    )
    is_blocked_by_balance: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )
    is_blocked: Mapped[bool] = mapped_column(
        Boolean, default=False, server_default=text("false")
    )

    def __str__(self):
        return self.name

    icon: ClassVar[str] = "fa-solid fa-user-circle"

    async def __admin_repr__(self, request: Request):
        return f'<span><i class="{self.icon}"></i> {escape(self.name)}</span>'

    async def __admin_select2_repr__(self, request: Request) -> str:
        return f'<span><i class="{self.icon}"></i> {escape(self.name)}</span>'
