import secrets
from datetime import datetime
from html import escape

from sqlalchemy import TIMESTAMP, Boolean, Integer, String, func
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column
from starlette.requests import Request

from app.db import DbBase


class ApiKeys(DbBase):
    __tablename__ = "api_keys"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    key: Mapped[str] = mapped_column(
        String, unique=True, index=True, default=lambda: secrets.token_urlsafe(32)
    )
    ip: Mapped[str] = mapped_column(INET, nullable=False, index=True)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    date_added: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), server_default=func.now(), index=True, nullable=False
    )

    def __str__(self):
        return f"ApiKey: {self.key[:8]}... ({self.ip})"

    async def __admin_repr__(self, request: Request):
        return f'<span><i class="fa-solid fa-key"></i> {escape(self.key[:8])}... ({escape(str(self.ip))})</span>'

    async def __admin_select2_repr__(self, request: Request) -> str:
        return f'<span><i class="fa-solid fa-key"></i> {escape(self.key[:8])}... ({escape(str(self.ip))})</span>'
