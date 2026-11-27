from ..config import Config
from .base import Notifier
from .telegram import TelegramNotifier


def get_notifiers(names: tuple[str, ...], config: Config) -> list[Notifier]:
    """Fábrica de canales. Añadir email = registrar una clase aquí y en el env."""

    registry = {
        "telegram": lambda: TelegramNotifier(
            config.telegram_bot_token, config.telegram_chat_id
        ),
    }
    desconocidos = [name for name in names if name not in registry]
    if desconocidos:
        raise ValueError(f"Notificadores desconocidos: {', '.join(desconocidos)}")
    return [registry[name]() for name in names]
