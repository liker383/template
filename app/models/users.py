from html import escape
from typing import ClassVar

from sqlalchemy import Boolean, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates
from starlette.requests import Request

from app.core.security import hash_password, validate_password
from app.db import DbBase


class User(DbBase):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    account_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    username: Mapped[str] = mapped_column(
        String, index=True, nullable=False, unique=True
    )
    email: Mapped[str] = mapped_column(String, index=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    full_name: Mapped[str] = mapped_column(String, nullable=False)

    account: Mapped["Account"] = relationship(back_populates="users", lazy="joined")

    __table_args__ = (
        UniqueConstraint("username", "account_id", name="uix_username_account_id"),
        UniqueConstraint("email", "account_id", name="uix_email_account_id"),
    )

    @validates("hashed_password")
    def _hash_password(self, key, value):
        password = validate_password(value)
        # убрала это т.к. не проверяет что пароль изменился
        # # если value уже совпадает с текущим хэшем — не трогаем
        # if getattr(self, "hashed_password", None) == value:
        #     return value
        return hash_password(password)

    @validates("email")
    def normalize_email(self, key, value):
        return value or None

    def __repr__(self):
        return f"<User(id={self.id}, account={self.account.name}, username={self.username})>"

    def __str__(self):
        return self.username

    icon: ClassVar[str] = "fa-solid fa-user"

    async def __admin_repr__(self, request: Request):
        return f'<span><i class="{self.icon}"></i> {escape(self.username)}</span>'

    async def __admin_select2_repr__(self, request: Request) -> str:
        return f'<span><i class="{self.icon}"></i> {escape(self.username)}</span>'
