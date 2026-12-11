from app.models import ApiKeys

from .base import BaseAdminView


class ApiKeysAdminView(BaseAdminView):
    def __init__(self, model):
        super().__init__(
            model,
            icon="fa-solid fa-key",
            menu_label="Api ключи",
        )

    fields = (
        ApiKeys.id,
        ApiKeys.key,
        ApiKeys.ip,
        ApiKeys.active,
        ApiKeys.date_added,
    )

    searchable_fields = (
        ApiKeys.id,
        ApiKeys.key,
        ApiKeys.ip,
    )
    sortable_fields = (
        ApiKeys.id,
        ApiKeys.key,
        ApiKeys.ip,
        ApiKeys.active,
        ApiKeys.date_added,
    )
    exclude_fields_from_edit = (
        ApiKeys.id,
        ApiKeys.date_added,
        ApiKeys.key,
    )

    exclude_fields_from_create = (
        ApiKeys.id,
        ApiKeys.date_added,
        ApiKeys.key,
    )
    page_size = 50
    page_size_options = (25, 50, 100, 200)
