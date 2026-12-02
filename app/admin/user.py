from sqlalchemy import or_
from starlette.requests import Request
from starlette_admin import StringField
from starlette_admin.exceptions import FormValidationError
from starlette_admin.fields import BooleanField, EmailField

from app.core.security import validate_password, verify_password
from app.exceptions import AccountLimitError
from app.models import Account, User

from .base import BaseAdminView
from .utils import is_create_request


class AccountNameField(StringField):
    async def parse_obj(self, request, obj) -> str:
        related_user = getattr(obj, "account", None)
        if related_user:
            name = getattr(related_user, "name", "Без имени")
            return name
        return "Нет аккаунта"


class UserAdminView(BaseAdminView):
    def __init__(self, model):
        super().__init__(
            model,
            icon="fa-solid fa-user",
            menu_label="Пользователи",
        )

    fields = (
        User.id,
        User.username,
        User.full_name,
        StringField(
            "new_password",
            label="Новый пароль",
        ),
        StringField(
            "password",
            label="Пароль",
            required=True,
        ),
        EmailField("email", label="Email"),
        BooleanField("is_admin", label="Админ"),
        BooleanField("is_active", label="Активен"),
        User.account,
    )

    exclude_fields_from_list = (
        "new_password",
        "password",
        "email",
    )
    exclude_fields_from_detail = (
        "new_password",
        "password",
    )
    exclude_fields_from_create = ("new_password",)
    exclude_fields_from_edit = ("password",)

    searchable_fields = (
        User.username,
        User.full_name,
        User.email,
        "account_name",
    )

    sortable_fields = (
        User.id,
        User.username,
        User.full_name,
        User.is_active,
        User.is_admin,
        "account_name",
    )
    # Указываем, по какому именно столбцу в связанной таблице вести сортировку
    sortable_field_mapping = {"account_name": Account.name}

    async def validate(self, request, data):
        errors = {}

        if not data.get("account"):
            errors["account"] = "Необходимо выбрать аккаунт"

        if is_create_request(request):
            password = data.get("password")
            if not password:
                errors["password"] = "Пароль обязателен"
            else:
                try:
                    validate_password(password)
                except ValueError as e:
                    errors["password"] = str(e)

        else:
            password = data.get("new_password")
            if password:
                try:
                    validate_password(password)
                except ValueError as e:
                    errors["new_password"] = str(e)

        if errors:
            raise FormValidationError(errors)

        await super().validate(request, data)

    async def before_create(self, request, data, obj):
        password = data.pop("password", None)

        if not password:
            raise FormValidationError({"password": "Пароль обязателен"})

        obj.hashed_password = password

    async def before_edit(self, request, data, obj):
        password = data.pop("new_password", None)

        if password:
            if verify_password(password, obj.hashed_password):
                raise FormValidationError(
                    {"new_password": "Новый пароль не должен совпадать с текущим"}
                )
            obj.hashed_password = password

    def get_search_query(self, request, term):
        query = super().get_search_query(request, term)

        if term:
            # .has() — коррелированный подзапрос, не требует join,
            # поэтому корректно работает и в find_all, и в count.
            query = or_(query, User.account.has(Account.name.ilike(f"%{term}%")))

        return query

    def get_list_query(self, request):
        # join нужен, чтобы работала сортировка по account_name
        # (см. sortable_field_mapping -> Account.name).
        return super().get_list_query(request).join(User.account)

    async def create(self, request, data):
        try:
            obj = await super().create(request, data)
            return obj
        except AccountLimitError as e:
            raise FormValidationError({"account": str(e)}) from None

    async def edit(self, request, pk, data):
        try:
            obj = await super().edit(request, pk, data)
            return obj
        except AccountLimitError as e:
            raise FormValidationError({"account": str(e)}) from None

    def can_delete(self, request: Request) -> bool:
        return True

    def can_create(self, request: Request) -> bool:
        return True

    def can_edit(self, request: Request) -> bool:
        return True
