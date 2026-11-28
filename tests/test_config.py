import pytest

from tech_news_daily.config import Config, load_environment


def test_debe_usar_valores_por_defecto():
    config = Config.from_env({})

    assert config.feeds == ("https://spectrum.ieee.org/feeds/feed.rss",)
    assert config.lookback_hours == 26
    assert config.max_items == 5
    assert config.notifiers == ("telegram",)
    assert config.telegram_bot_token == ""
    assert config.telegram_chat_id == ""


def test_debe_leer_las_variables_de_entorno():
    config = Config.from_env(
        {
            "FEEDS": "https://a.example, https://b.example",
            "LOOKBACK_HOURS": "12",
            "MAX_ITEMS": "9",
            "NOTIFIERS": "telegram",
            "TELEGRAM_BOT_TOKEN": "TOKEN",
            "TELEGRAM_CHAT_ID": "12345",
        }
    )

    assert config.feeds == ("https://a.example", "https://b.example")
    assert config.lookback_hours == 12
    assert config.max_items == 9
    assert config.telegram_bot_token == "TOKEN"
    assert config.telegram_chat_id == "12345"


def test_debe_ignorar_espacios_y_valores_vacios_en_feeds():
    config = Config.from_env({"FEEDS": " https://a.example , , https://b.example "})

    assert config.feeds == ("https://a.example", "https://b.example")


def test_debe_cargar_el_archivo_env_sin_sobrescribir_el_entorno(tmp_path, monkeypatch):
    archivo = tmp_path / ".env"
    archivo.write_text(
        "MAX_ITEMS=7\nTELEGRAM_BOT_TOKEN=DEL_ARCHIVO\n# comentario\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "DEL_ENTORNO")

    env = load_environment(archivo)

    assert env["MAX_ITEMS"] == "7"
    assert env["TELEGRAM_BOT_TOKEN"] == "DEL_ENTORNO"


def test_debe_rechazar_valores_numericos_invalidos():
    with pytest.raises(ValueError, match="LOOKBACK_HOURS"):
        Config.from_env({"LOOKBACK_HOURS": "abc"})
    with pytest.raises(ValueError, match="MAX_ITEMS"):
        Config.from_env({"MAX_ITEMS": "0"})


def test_debe_rechazar_feeds_que_no_sean_http():
    with pytest.raises(ValueError, match="FEEDS"):
        Config.from_env({"FEEDS": "file:///etc/passwd"})
    with pytest.raises(ValueError, match="FEEDS"):
        Config.from_env({"FEEDS": "https://ok.example, ftp://mal.example"})
