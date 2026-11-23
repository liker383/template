import os

from pydantic import BaseModel


class LoggerConfig(BaseModel):
    # log_path: str
    newbwc_core_bot_token: str
    newbwc_core_warning_chat_id: int
    newbwc_core_error_chat_id: int
    newbwc_core_admin_chat_id: int

    # Рассылка в Telegram: не чаще одного сообщения в этот интервал (в секундах).
    # Bot API разрешает ~1 msg/sec в один чат, поэтому по умолчанию 1.0.
    telegram_min_interval: float = 1.0
    # Сколько раз повторять отправку при 429 (Too Many Requests), уважая retry_after.
    telegram_max_retries: int = 5

    @property
    def log_path(self):
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
        return os.path.join(base_dir, "log")
