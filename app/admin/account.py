from starlette.requests import Request
from starlette_admin.fields import BooleanField, StringField

from app.models import Account

from .base import BaseAdminView


class AccountAdminView(BaseAdminView):
    def __init__(self, model):
        super().__init__(
            model,
            icon="fa-solid fa-building",
            menu_label="Аккаунты",
        )

    fields = (
        Account.id,
        StringField("name", label="Название", required=True),
        BooleanField("is_blocked", label="Заблокирован"),
        BooleanField("is_blocked_by_balance", label="Заблокирован по балансу"),
    )

    searchable_fields = (Account.name,)
    sortable_fields = (Account.id, Account.name)

    def can_delete(self, request: Request) -> bool:
        return True

    def can_create(self, request: Request) -> bool:
        return True

    def can_edit(self, request: Request) -> bool:
        return True
