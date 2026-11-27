import json
import logging
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..models import OutgoingMessage
from ..utils import http_url

API_BASE = "https://api.telegram.org"
MAX_TEXT_LENGTH = 4096
MAX_CAPTION_LENGTH = 1024

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(
        self,
        token: str,
        chat_id: str,
        *,
        opener: Callable[..., object] = urlopen,
        timeout: int = 10,
    ) -> None:
        if not token or not chat_id:
            raise ValueError("Faltan TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID")
        base = f"{API_BASE}/bot{token}"
        self.url = f"{base}/sendMessage"
        self.photo_url = f"{base}/sendPhoto"
        self._token = token
        self.chat_id = chat_id
        self._opener = opener
        self.timeout = timeout

    def send(self, mensaje: OutgoingMessage | str) -> None:
        if isinstance(mensaje, OutgoingMessage):
            texto, imagen = mensaje.text, mensaje.image_url
        else:
            texto, imagen = mensaje, None

        imagen_validada = http_url(imagen)
        if imagen_validada:
            if len(texto) > MAX_CAPTION_LENGTH:
                raise ValueError(f"El caption no puede superar {MAX_CAPTION_LENGTH} caracteres")
            try:
                self._post(
                    self.photo_url,
                    {"chat_id": self.chat_id, "photo": imagen_validada, "caption": texto},
                )
            except RuntimeError as exc:
                # Algunos sites bloquean al descargador de Telegram: no perdemos la noticia.
                logger.warning("Foto no enviada; se envía el texto (%s)", exc)
                self._enviar_texto(texto)
            return

        self._enviar_texto(texto)

    def _enviar_texto(self, texto: str) -> None:
        if len(texto) > MAX_TEXT_LENGTH:
            raise ValueError(f"El texto no puede superar {MAX_TEXT_LENGTH} caracteres")
        self._post(
            self.url,
            {
                "chat_id": self.chat_id,
                "text": texto,
                "disable_web_page_preview": True,
            },
        )

    def _post(self, url: str, payload: dict[str, object]) -> None:
        try:
            data = json.dumps(payload).encode("utf-8")
            request = Request(
                url,
                data=data,
                headers={"Content-Type": "application/json"},
            )
            with self._opener(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except HTTPError as exc:
            # La excepción original contiene la URL con el token: no propagarla.
            detalle = self._detalle_http(exc)
            mensaje = f"Telegram devolvió HTTP {exc.code}"
            raise RuntimeError(f"{mensaje}: {detalle}" if detalle else mensaje) from None
        except URLError:
            raise RuntimeError("No se pudo conectar con Telegram") from None
        except json.JSONDecodeError:
            raise RuntimeError("Telegram devolvió una respuesta inválida") from None
        except (TypeError, ValueError):
            # Request puede incluir la URL con el token en el mensaje.
            raise RuntimeError("No se pudo preparar la petición a Telegram") from None

        if not isinstance(body, dict):
            raise RuntimeError("Telegram devolvió una respuesta inválida")
        if not body.get("ok"):
            raise RuntimeError(f"Error de Telegram: {body.get('description', 'desconocido')}")

    def _detalle_http(self, exc: HTTPError) -> str:
        try:
            cuerpo = json.loads(exc.read().decode("utf-8"))
            detalle = cuerpo.get("description", "") if isinstance(cuerpo, dict) else ""
        except Exception:
            detalle = ""
        return str(detalle).replace(self._token, "***")
