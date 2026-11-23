from fastapi import Request
from markupsafe import Markup
from sqlalchemy import String, cast, or_
from starlette_admin import IntegerField, RequestAction, RowActionsDisplayType
from starlette_admin.contrib.sqla import ModelView
from starlette_admin.exceptions import ActionFailed


class BaseAdminView(ModelView):
    page_size = 50
    page_size_options = (25, 50, 100, 200)

    exporters = ()
    importers = ()

    row_actions_display_type = RowActionsDisplayType.KEBAB

    searchable_field_mapping = {}

    @staticmethod
    def _parse_filter_string(raw: str):
        tree = ModelView._parse_filter_string(raw)

        def normalize(node):
            if "rules" in node:
                for rule in node["rules"]:
                    normalize(rule)
            elif node.get("filter") in {"owner_in", "owner1_in", "owner2_in"}:
                values = node.get("value")
                if isinstance(values, list):
                    # В этой версии парсер не снимает кавычки с элементов списка.
                    node["value"] = [
                        value[1:-1]
                        if isinstance(value, str)
                        and value.startswith('"')
                        and value.endswith('"')
                        else value
                        for value in values
                    ]

        normalize(tree)
        return tree

    def _apply_default_filter(
        self, request: Request, query, field_name: str, default_clause
    ):
        """Дефолтный фильтр только для списка, пока пользователь сам не выставил фильтр по этому полю."""
        if getattr(request.state, "action", None) != RequestAction.LIST:
            return query
        if f"{field_name}__" in (request.query_params.get("filter") or ""):
            return query
        return query.where(default_clause)

    def is_accessible(self, request: Request) -> bool:
        return True

    def can_view_detail(self, request: Request) -> bool:
        return True

    def can_delete(self, request: Request) -> bool:
        return False

    def can_create(self, request: Request) -> bool:
        return False

    def can_edit(self, request: Request) -> bool:
        return False

    async def _serialize_related_objects(
        self,
        request: Request,
        objects,
        fields,
    ) -> list[dict] | None:
        if objects is None:
            return None

        serialized_objects = []

        for obj in objects:
            serialized_obj = {}

            for field in fields:
                value = await field.parse_obj(request, obj)
                serialized_obj[field.name] = await self.serialize_field_value(
                    value,
                    field,
                    request,
                )

            serialized_objects.append(serialized_obj)

        return serialized_objects

    async def serialize(self, obj, request, *args, **kwargs):
        data = await super().serialize(obj, request, *args, **kwargs)
        # Переносы на <br> подменяем только для отображения (список/детальная).
        # На формах создания/редактирования текст должен оставаться сырым,
        # иначе <br> попадёт в <textarea> и уйдёт в базу при сохранении.
        if getattr(request.state, "action", None) not in (
            RequestAction.LIST,
            RequestAction.DETAIL,
        ):
            return data
        for key, value in data.items():
            if key != "_meta" and isinstance(value, str) and "\n" in value.strip():
                data[key] = Markup("<br>").join(value.strip().splitlines())
        return data

    async def delete(self, request: Request, pks: list) -> int | None:
        try:
            return await super().delete(request, pks)
        except Exception as exc:
            raise ActionFailed(str(exc)) from exc

    def get_search_query(self, request: Request, term: str):
        term = term.replace("/", "&#047;")
        term_pattern = term.replace(" ", "%")

        clauses = []

        for field in self.get_fields_list(request):
            if not field.searchable:
                continue

            attr = self.searchable_field_mapping.get(field.name)

            if attr is None:
                attr = getattr(self.model, field.name, None)

            if attr is None:
                continue

            if type(field) == IntegerField and term.isdigit():
                clauses.append(attr == int(term))
            else:
                clauses.append(
                    cast(attr, String).ilike(f"%{term_pattern}%"),
                )

        return or_(*clauses)
