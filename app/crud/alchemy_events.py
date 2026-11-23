"""ORM-события SQLAlchemy.

Слушатели навешиваются на модели в момент ИМПОРТА этого модуля — поэтому он
импортируется в app/main.py с пометкой "НЕ УДАЛЯТЬ!". Без импорта события
просто не зарегистрируются.

Как добавить обработчик — декорируем функцию через `on(...)`:

    @on(User, "after_insert")
    def _user_created(mapper, connection, target):
        ...

Полезные события маппера: before_insert / after_insert, before_update /
after_update, before_delete / after_delete.
Событиями уровня сессии (before_flush, after_commit, ...) удобно делать
отложенные побочные эффекты.

ВАЖНО: обработчики after_insert/after_update/after_delete выполняются ВНУТРИ
транзакции (flush ещё не закоммичен). Нельзя делать блокирующий сетевой I/O и
нельзя трогать БД через ту же `connection` новыми ORM-запросами. Для внешних
побочных эффектов (Redis, очереди, уведомления) собирайте данные в обработчике,
а саму отправку делайте после коммита — например, через RQ-очередь.
"""

import os
from typing import ClassVar

from sqlalchemy import event

from app.core import get_alert_logger
from app.models import Account, User  # noqa: F401  (нужны для регистрации событий)

logger = get_alert_logger(
    os.path.splitext(os.path.basename(__file__))[0], os.path.dirname(__file__)
)


class AlchemyEvents:
    """Реестр навешанных слушателей — для интроспекции и тестов."""

    registered: ClassVar[list[str]] = []


def on(target, identifier: str):
    """Декоратор: регистрирует функцию как слушателя события `identifier`
    на `target` (модель, маппер или сессию)."""

    def decorator(func):
        event.listen(target, identifier, func)
        AlchemyEvents.registered.append(
            f"{getattr(target, '__name__', target)}.{identifier} -> {func.__name__}"
        )
        return func

    return decorator


# === Заготовки обработчиков ===================================================
# Раскомментируйте и допишите под свою логику.
#
# @on(User, "after_insert")
# def _user_created(mapper, connection, target: User):
#     logger.info(f"Создан пользователь: {target.username} (account={target.account_id})")
#
# @on(User, "after_delete")
# def _user_deleted(mapper, connection, target: User):
#     logger.info(f"Удалён пользователь: {target.username}")
