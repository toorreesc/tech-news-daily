from datetime import datetime, timezone
from typing import Iterable

from .models import Article, OutgoingMessage
from .utils import SUMMARY_LIMIT, http_url

MAX_MESSAGE_LENGTH = 3500  # Telegram permite 4096; dejamos margen.
MAX_CAPTION_LENGTH = 1024  # Límite real de Telegram para sendPhoto.
HEADER = "Tech News · {date:%d-%m}\n\n"


def _truncate(text: str, limit: int) -> str:
    if limit <= 0:
        return ""
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _tail(article: Article) -> str:
    return f" — {article.source}\n{article.link}"


def _block(article: Article, available: int, summary: str | None = None) -> str:
    """Bloque de un artículo; el enlace nunca se recorta."""

    resumen = article.summary.strip() if summary is None else summary.strip()
    prefijo = "• "
    fuente = f" — {article.source}"
    enlace = article.link

    if not resumen:
        fijo = f"{fuente}\n{enlace}"
        titulo_hasta = max(1, available - len(prefijo) - len(fijo) - 1)
        return f"{prefijo}{_truncate(article.title, titulo_hasta)}{fijo}"

    presupuesto = (
        available - len(prefijo) - len(fuente) - 2 - len(enlace) - 1  # dos saltos + elipsis
    )
    if presupuesto <= 1:
        return _block(article, available, summary="")

    resumen_hasta = min(SUMMARY_LIMIT, max(1, presupuesto - 1))
    titulo_hasta = max(1, presupuesto - resumen_hasta)
    return (
        f"{prefijo}{_truncate(article.title, titulo_hasta)}{fuente}\n"
        f"{_truncate(resumen, resumen_hasta)}\n{enlace}"
    )


def format_messages(
    articles: Iterable[Article],
    *,
    max_length: int = MAX_MESSAGE_LENGTH,
    date: datetime | None = None,
) -> list[OutgoingMessage]:
    """Agrupa artículos en mensajes; como máximo uno lleva foto."""

    items = list(articles)
    if not items:
        return []

    date = date or datetime.now(timezone.utc)
    header = HEADER.format(date=date)
    if len(header) > max_length:
        header = _truncate(header, max_length)

    messages: list[OutgoingMessage] = []
    current = header
    has_content = False
    header_used = False
    photo_used = False

    for article in items:
        image_url = http_url(article.image_url)

        if image_url and not photo_used:
            if has_content:
                messages.append(OutgoingMessage(current.rstrip()))
                current = ""
                has_content = False

            caption_limit = min(MAX_CAPTION_LENGTH, max_length)
            prefix = current if not header_used else ""
            minimo = len(prefix) + len("• ") + 1 + len(_tail(article))
            if minimo > caption_limit:
                raise ValueError("max_length es demasiado pequeño para conservar el enlace")
            caption = prefix + _block(article, caption_limit - len(prefix))
            messages.append(OutgoingMessage(caption.rstrip(), image_url))
            header_used = True
            photo_used = True
            current = ""
            has_content = False
            continue

        separador = "\n\n" if has_content else ""
        disponible = max_length - len(current) - len(separador)
        minimo = len("• ") + 1 + len(_tail(article))

        if minimo > disponible and has_content:
            messages.append(OutgoingMessage(current.rstrip()))
            current = ""
            separador = ""
            has_content = False
            disponible = max_length

        if minimo > disponible:
            raise ValueError("max_length es demasiado pequeño para conservar el enlace")

        current += separador + _block(article, disponible)
        has_content = True
        header_used = True

    if has_content:
        messages.append(OutgoingMessage(current.rstrip()))

    return [mensaje for mensaje in messages if mensaje.text]
