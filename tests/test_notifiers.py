import pytest

from tech_news_daily.config import Config
from tech_news_daily.notifiers import get_notifiers
from tech_news_daily.notifiers.telegram import TelegramNotifier


def config():
    return Config(
        feeds=("https://example.com/rss",),
        lookback_hours=26,
        max_items=5,
        notifiers=("telegram",),
        telegram_bot_token="TOKEN",
        telegram_chat_id="12345",
    )


def test_debe_crear_un_notificador_de_telegram():
    notificadores = get_notifiers(("telegram",), config())

    assert len(notificadores) == 1
    assert isinstance(notificadores[0], TelegramNotifier)


def test_debe_rechazar_un_notificador_desconocido():
    with pytest.raises(ValueError, match="whatsapp"):
        get_notifiers(("whatsapp",), config())
