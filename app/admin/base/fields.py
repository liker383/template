from dataclasses import dataclass
from datetime import UTC
from zoneinfo import ZoneInfo

from starlette_admin import DateField, DateTimeField

LOCAL_TZ = ZoneInfo("Asia/Irkutsk")


@dataclass
class LocalDateTimeField(DateTimeField):
    output_format: str | None = "%d.%m.%Y %H:%M:%S"
    form_alt_format: str | None = "d.m.Y H:i:S"

    async def parse_form_data(self, request, form_data):
        value = await super().parse_form_data(request, form_data)
        if value is not None and value.tzinfo is None:
            # starlette-admin отдаёт naive в database_timezone (у тебя UTC)
            value = value.replace(tzinfo=UTC)
        return value


@dataclass
class LocalDateField(DateField):
    output_format: str | None = "%d.%m.%Y"
    required = False
