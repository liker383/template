from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import selectinload

from app.db import async_connection
from app.models import Account, ApiKeys, User
from app.schemas import AccountPydantic, UserPydantic


class UserWorkASync:
    @staticmethod
    @async_connection
    async def get_admin_user_by_username(
        username: str, **kwargs
    ) -> UserPydantic | None:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        result = await session.execute(
            select(User)
            .join(User.account)
            .where(User.username == username)
            .where(User.is_active)
            .where(User.is_admin)
            .where(Account.name == "admin")
        )
        user = result.scalar_one_or_none()
        return UserPydantic.model_validate(user) if user else None

    @staticmethod
    @async_connection
    async def get_user_by_username(username: str, **kwargs) -> UserPydantic | None:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        result = await session.execute(
            select(User).where(User.username == username).where(User.is_active)
        )
        user = result.scalar_one_or_none()
        return UserPydantic.model_validate(user) if user else None

    @staticmethod
    @async_connection
    async def get_accounts(**kwargs) -> list[AccountPydantic]:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        result = await session.execute(select(Account))
        accounts = result.scalars().all()
        return [AccountPydantic.model_validate(account) for account in accounts]

    @staticmethod
    @async_connection
    async def get_account(
        account_id: int | None = None, account_name: str | None = None, **kwargs
    ) -> AccountPydantic | None:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        stmt = select(Account)
        if account_id is not None:
            stmt = stmt.where(Account.id == account_id)
        if account_name is not None:
            stmt = stmt.where(Account.name == account_name)
        stmt = stmt.options(selectinload(Account.users))
        result = await session.execute(stmt)
        account = result.scalar_one_or_none()
        return AccountPydantic.model_validate(account) if account else None

    @staticmethod
    @async_connection
    async def get_user(
        user_id: int | None = None, user_name: str | None = None, **kwargs
    ) -> UserPydantic | None:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        stmt = select(User)
        if user_id is not None:
            stmt = stmt.where(User.id == user_id)
        if user_name is not None:
            stmt = stmt.where(User.username == user_name)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        return UserPydantic.model_validate(user) if user else None

    @staticmethod
    @async_connection
    async def create_account(account, **kwargs) -> AccountPydantic:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        new_account = Account(**account.model_dump())
        session.add(new_account)
        await session.flush()
        stmt = select(Account).where(Account.id == new_account.id)
        result = await session.execute(stmt)
        return AccountPydantic.model_validate(result.scalar_one())

    @staticmethod
    @async_connection
    async def create_user(user, **kwargs) -> UserPydantic:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        new_user = User(**user.model_dump(exclude=["password"]))
        session.add(new_user)
        await session.flush()
        stmt = select(User).where(User.id == new_user.id)
        result = await session.execute(stmt)
        return UserPydantic.model_validate(result.scalar_one())

    @staticmethod
    @async_connection
    async def update_user(user, **kwargs) -> UserPydantic:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        if user.id:
            result = await session.execute(select(User).filter_by(id=user.id))
            existing_user = result.scalar_one_or_none()
        else:
            result = await session.execute(
                select(User).filter_by(
                    account_id=user.account_id,
                    username=user.username,
                )
            )
            existing_user = result.scalar_one_or_none()
        if not existing_user:
            raise SQLAlchemyError("User not found")
        for key, value in user.model_dump(
            exclude={"id", "password"}, exclude_unset=True
        ).items():
            setattr(existing_user, key, value)
        await session.flush()
        return UserPydantic.model_validate(existing_user)

    @staticmethod
    @async_connection
    async def update_account(account, **kwargs) -> AccountPydantic:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        existing_account = None
        if account.id:
            result = await session.execute(select(Account).filter_by(id=account.id))
            existing_account = result.scalar_one_or_none()
        if not existing_account:
            raise SQLAlchemyError("Account not found")
        for key, value in account.model_dump(
            exclude={"id"}, exclude_unset=True
        ).items():
            setattr(existing_account, key, value)
        await session.flush()
        return AccountPydantic.model_validate(existing_account)

    @staticmethod
    @async_connection
    async def delete_user(user_id: int, **kwargs) -> bool:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        stmt = select(User).filter_by(id=user_id)
        result = await session.execute(stmt)
        user = result.scalar_one_or_none()
        if not user:
            return False
        await session.delete(user)
        return True

    @staticmethod
    @async_connection
    async def delete_account(account_id: int, **kwargs) -> bool:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        stmt = select(Account).filter_by(id=account_id)
        result = await session.execute(stmt)
        account = result.scalar_one_or_none()
        if not account:
            return False
        await session.delete(account)
        return True

    @staticmethod
    @async_connection
    async def get_accounts_list(**kwargs) -> list:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        stmt = select(Account).where(Account.id > 0)
        result = await session.execute(stmt)
        accounts = result.scalars().all()
        return [AccountPydantic.model_validate(account) for account in accounts]

    @staticmethod
    @async_connection
    async def get_users_list(account_id: int, **kwargs) -> list:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")
        stmt = select(User).where(User.account_id == account_id)
        result = await session.execute(stmt)
        users = result.scalars().all()
        return [UserPydantic.model_validate(user) for user in users]

    @staticmethod
    @async_connection
    async def verify_api_key(ip: str, token: str, **kwargs) -> bool:
        session = kwargs.get("session")
        if not session:
            raise SQLAlchemyError("Session not provided")

        # Нормализуем IP (убираем IPv4-mapped IPv6 префикс)
        try:
            normalized_ip = str(ipaddress.ip_address(ip))
        except ValueError:
            return False

        result = await session.execute(
            select(ApiKeys)
            .where(ApiKeys.ip == normalized_ip)
            .where(ApiKeys.key == token)
            .where(ApiKeys.active)
        )
        key = result.scalar_one_or_none()
        return key is not None
