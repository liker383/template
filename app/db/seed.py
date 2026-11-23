from sqlalchemy.exc import SQLAlchemyError

from app.db import sync_connection
from app.models import Account, User

FAKE_ADMIN_USER = User(
    account_id=-1,
    username="admin",
    hashed_password="password1",
    is_active=True,
    is_admin=True,
    full_name="admin",
)

INIT_ACCOUNT = Account(id=-1, name="admin")


def make_admin_user() -> User:
    return User(
        account_id=-1,
        username="admin",
        hashed_password="password1",
        is_active=True,
        is_admin=True,
        full_name="admin",
    )


def make_admin_account() -> Account:
    return Account(
        id=-1,
        name="admin",
    )


@sync_connection
def init_admin(**kwargs):
    session = kwargs.get("session")
    if not session:
        raise SQLAlchemyError("No session provided")

    try:
        # === ACCOUNT ===
        account = session.get(Account, INIT_ACCOUNT.id)
        admin = (
            session.query(User)
            .filter_by(
                username=FAKE_ADMIN_USER.username, account_id=FAKE_ADMIN_USER.account_id
            )
            .first()
        )

        # Удаляем существующие записи если они есть
        if admin:
            session.delete(admin)
            print("✗ Existing admin deleted")
        if account:
            session.delete(account)
            print("✗ Existing account deleted")
        session.commit()
        session.add(make_admin_account())
        session.add(make_admin_user())
        session.commit()
        print("✔ Default admin created successfully")

    except Exception:
        session.rollback()
        raise


if __name__ == "__main__":
    init_admin()
