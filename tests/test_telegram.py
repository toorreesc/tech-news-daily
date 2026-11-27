import json
from urllib.error import HTTPError, URLError

import pytest

from tech_news_daily.models import OutgoingMessage
from tech_news_daily.notifiers.telegram import TelegramNotifier


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.body).encode("utf-8")


def test_debe_enviar_el_texto_al_chat_correcto():
    seen = {}

    def opener(request, timeout=None):
        seen["url"] = request.full_url
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        seen["timeout"] = timeout
        return FakeResponse({"ok": True})

    TelegramNotifier("TOKEN", "12345", opener=opener).send(OutgoingMessage("Hola"))

    assert seen["url"] == "https://api.telegram.org/botTOKEN/sendMessage"
    assert seen["payload"] == {
        "chat_id": "12345",
        "text": "Hola",
        "disable_web_page_preview": True,
    }
    assert seen["timeout"] == 10


def test_debe_enviar_una_foto_con_caption():
    seen = {}

    def opener(request, timeout=None):
        seen["url"] = request.full_url
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        return FakeResponse({"ok": True})

    mensaje = OutgoingMessage("Texto del resumen", "https://img.example/foto.jpg")
    TelegramNotifier("TOKEN", "12345", opener=opener).send(mensaje)

    assert seen["url"] == "https://api.telegram.org/botTOKEN/sendPhoto"
    assert seen["payload"] == {
        "chat_id": "12345",
        "photo": "https://img.example/foto.jpg",
        "caption": "Texto del resumen",
    }


def test_debe_lanzar_error_si_telegram_responde_que_no_esta_bien():
    def opener(request, timeout=None):
        return FakeResponse({"ok": False, "description": "chat no encontrado"})

    with pytest.raises(RuntimeError, match="chat no encontrado"):
        TelegramNotifier("TOKEN", "12345", opener=opener).send(OutgoingMessage("Hola"))


def test_no_debe_exponer_el_token_en_los_errores_de_red():
    def opener(request, timeout=None):
        raise HTTPError(request.full_url, 401, "Unauthorized", {}, None)

    with pytest.raises(RuntimeError) as error:
        TelegramNotifier("TOKEN_SECRETO", "12345", opener=opener).send(
            OutgoingMessage("Hola")
        )

    assert "TOKEN_SECRETO" not in str(error.value)


def test_no_debe_exponer_el_token_en_url_error():
    def opener(request, timeout=None):
        raise URLError("TOKEN_SECRETO")

    with pytest.raises(RuntimeError, match="No se pudo conectar") as error:
        TelegramNotifier("TOKEN_SECRETO", "12345", opener=opener).send(
            OutgoingMessage("Hola")
        )

    assert "TOKEN_SECRETO" not in str(error.value)


def test_no_debe_exponer_el_token_en_errores_de_foto():
    def opener(request, timeout=None):
        raise HTTPError(request.full_url, 401, "Unauthorized", {}, None)

    with pytest.raises(RuntimeError) as error:
        TelegramNotifier("TOKEN_SECRETO", "12345", opener=opener).send(
            OutgoingMessage("Hola", "https://img.example/foto.jpg")
        )

    assert "TOKEN_SECRETO" not in str(error.value)


def test_no_debe_exponer_el_token_si_la_peticion_no_se_puede_construir(monkeypatch):
    def bad_request(url, *args, **kwargs):
        raise ValueError(f"URL inválida: {url}")

    monkeypatch.setattr("tech_news_daily.notifiers.telegram.Request", bad_request)

    with pytest.raises(RuntimeError) as error:
        TelegramNotifier("TOKEN_SECRETO", "12345", opener=lambda *_: None).send(
            OutgoingMessage("Hola")
        )

    assert "TOKEN_SECRETO" not in str(error.value)


def test_debe_ignorar_una_url_de_foto_que_no_sea_http():
    seen = {}

    def opener(request, timeout=None):
        seen["url"] = request.full_url
        return FakeResponse({"ok": True})

    mensaje = OutgoingMessage("Texto", "javascript:alert(1)")
    TelegramNotifier("TOKEN", "12345", opener=opener).send(mensaje)

    assert seen["url"] == "https://api.telegram.org/botTOKEN/sendMessage"


def test_debe_ignorar_una_url_de_foto_con_credenciales():
    seen = {}

    def opener(request, timeout=None):
        seen["url"] = request.full_url
        return FakeResponse({"ok": True})

    mensaje = OutgoingMessage("Texto", "https://usuario:clave@img.example/foto.jpg")
    TelegramNotifier("TOKEN", "12345", opener=opener).send(mensaje)

    assert seen["url"] == "https://api.telegram.org/botTOKEN/sendMessage"


def test_debe_rechazar_un_texto_que_exceda_el_limite_de_telegram():
    with pytest.raises(ValueError, match="4096"):
        TelegramNotifier("TOKEN", "12345", opener=lambda *_: None).send(
            OutgoingMessage("x" * 4097)
        )


def test_debe_rechazar_un_caption_que_exceda_el_limite_de_telegram():
    with pytest.raises(ValueError, match="1024"):
        TelegramNotifier("TOKEN", "12345", opener=lambda *_: None).send(
            OutgoingMessage("x" * 1025, "https://img.example/foto.jpg")
        )


def test_debe_tratar_una_respuesta_que_no_sea_objeto_como_error():
    def opener(request, timeout=None):
        return FakeResponse([])

    with pytest.raises(RuntimeError, match="inválida"):
        TelegramNotifier("TOKEN", "12345", opener=opener).send(OutgoingMessage("Hola"))


def test_debe_enviar_el_texto_si_telegram_no_puede_descargar_la_foto():
    vistos = []

    def opener(request, timeout=None):
        vistos.append((request.full_url, json.loads(request.data.decode("utf-8"))))
        if request.full_url.endswith("/sendPhoto"):
            raise HTTPError(request.full_url, 400, "Bad Request", {}, None)
        return FakeResponse({"ok": True})

    TelegramNotifier("TOKEN", "12345", opener=opener).send(
        OutgoingMessage("Texto del resumen", "https://img.example/foto.jpg")
    )

    assert len(vistos) == 2
    assert vistos[0][0].endswith("/sendPhoto")
    assert vistos[1][0].endswith("/sendMessage")
    assert vistos[1][1]["text"] == "Texto del resumen"


def test_debe_levantar_el_error_si_falla_tambien_el_texto_de_respaldo():
    def opener(request, timeout=None):
        raise HTTPError(request.full_url, 400, "Bad Request", {}, None)

    with pytest.raises(RuntimeError, match="HTTP 400"):
        TelegramNotifier("TOKEN", "12345", opener=opener).send(
            OutgoingMessage("Texto", "https://img.example/foto.jpg")
        )


def test_debe_mostrar_la_descripcion_del_error_sin_revelar_el_token():
    class ErrorConCuerpo(HTTPError):
        def __init__(self, url, body):
            super().__init__(url, 400, "Bad Request", {}, None)
            self.cuerpo = body

        def read(self):
            return self.cuerpo

    def opener(request, timeout=None):
        raise ErrorConCuerpo(
            request.full_url,
            b'{"description":"Bad Request: fallo con TOKEN_SECRETO"}',
        )

    with pytest.raises(RuntimeError) as error:
        TelegramNotifier("TOKEN_SECRETO", "12345", opener=opener).send(OutgoingMessage("Hola"))

    assert "fallo con ***" in str(error.value)
    assert "TOKEN_SECRETO" not in str(error.value)


def test_debe_rechazar_credenciales_vacias():
    with pytest.raises(ValueError):
        TelegramNotifier("", "12345")
    with pytest.raises(ValueError):
        TelegramNotifier("TOKEN", "")
