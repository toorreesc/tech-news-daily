import ipaddress
import logging
import socket
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Callable, Iterable
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

import feedparser

from .models import Article
from .utils import SUMMARY_LIMIT, http_url

logger = logging.getLogger(__name__)
DEFAULT_TIMEOUT = 15
MAX_FEED_BYTES = 5_000_000
SOURCE_LIMIT = 80
USER_AGENT = "tech-news-daily/1.0"

Parser = Callable[[bytes], object]
Downloader = Callable[[str, int], bytes]


class _HtmlInfo(HTMLParser):
    """Texto visible y primera imagen de un fragmento HTML del feed."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.image: str | None = None
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self._skip += 1
        if tag == "img" and self.image is None:
            self.image = dict(attrs).get("src")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def _host(url: str) -> str:
    """Nombre de host sin credenciales, seguro para logs."""

    return urlsplit(url).hostname or "(url inválida)"


def _validate_feed_url(url: str) -> None:
    """Solo permite feeds http(s) cuyo host resuelva a una IP pública."""

    if http_url(url) is None:
        raise ValueError("URL de feed no válida")
    try:
        direcciones = socket.getaddrinfo(urlsplit(url).hostname or "", None)
    except OSError:
        return  # La apertura de la conexión ya fallará por su propio motivo.

    for direccion in direcciones:
        ip = ipaddress.ip_address(direccion[4][0])
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
        ):
            raise ValueError("El feed apunta a una dirección no pública")


class _SafeRedirect(HTTPRedirectHandler):
    """Comprueba cada salto antes de seguir una redirección."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        _validate_feed_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download(url: str, timeout: int = DEFAULT_TIMEOUT) -> bytes:
    _validate_feed_url(url)
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with build_opener(_SafeRedirect()).open(request, timeout=timeout) as response:
        _validate_feed_url(response.geturl())
        datos = response.read(MAX_FEED_BYTES + 1)
    if len(datos) > MAX_FEED_BYTES:
        raise ValueError("Feed demasiado grande")
    return datos


def _html_info(value: object) -> tuple[str, str | None]:
    if not isinstance(value, str) or not value.strip():
        return "", None
    parser = _HtmlInfo()
    try:
        parser.feed(value)
        parser.close()
    except Exception:
        return " ".join(value.split()), None
    return " ".join(" ".join(parser.parts).split()), parser.image


def _excerpt(text: str) -> str:
    text = " ".join(text.split())
    if len(text) <= SUMMARY_LIMIT:
        return text
    return text[: SUMMARY_LIMIT - 1] + "…"


def _source(value: object, fallback: str) -> str:
    texto = " ".join(str(value or "").split())
    return texto[:SOURCE_LIMIT] or fallback


def _entry_summary(entry: object) -> str:
    for key in ("summary", "description"):
        text, _ = _html_info(entry.get(key))  # type: ignore[attr-defined]
        if text:
            return _excerpt(text)

    for item in entry.get("content") or []:  # type: ignore[attr-defined]
        if not isinstance(item, dict):
            continue
        text, _ = _html_info(item.get("value"))
        if text:
            return _excerpt(text)
    return ""


def _entry_image(entry: object) -> str | None:
    for key in ("media_thumbnail", "media_content"):
        for item in entry.get(key) or []:  # type: ignore[attr-defined]
            if not isinstance(item, dict):
                continue
            mime = (item.get("type") or "").lower()
            if mime and not mime.startswith("image/"):
                continue
            url = http_url(item.get("url") or item.get("href"))
            if url:
                return url

    for item in entry.get("enclosures") or []:  # type: ignore[attr-defined]
        if not isinstance(item, dict):
            continue
        mime = (item.get("type") or "").lower()
        if mime and not mime.startswith("image/"):
            continue
        url = http_url(item.get("href") or item.get("url"))
        if url:
            return url

    for key in ("summary", "description"):
        _, image = _html_info(entry.get(key))  # type: ignore[attr-defined]
        url = http_url(image)
        if url:
            return url

    for item in entry.get("content") or []:  # type: ignore[attr-defined]
        if not isinstance(item, dict):
            continue
        _, image = _html_info(item.get("value"))
        url = http_url(image)
        if url:
            return url
    return None


def _published_utc(entry: object) -> datetime | None:
    for key in ("published_parsed", "updated_parsed"):
        value = entry.get(key)  # type: ignore[attr-defined]
        if not value:
            continue
        try:
            return datetime(*value[:6], tzinfo=timezone.utc)
        except (TypeError, ValueError):
            continue
    return None


def fetch(
    feeds: Iterable[str],
    *,
    parse: Parser = feedparser.parse,
    download: Downloader = _download,
    timeout: int = DEFAULT_TIMEOUT,
) -> list[Article]:
    """Descarga cada feed y devuelve artículos normalizados; un feed roto no aborta."""

    articles: list[Article] = []
    for url in feeds:
        try:
            result = parse(download(url, timeout))
        except Exception as exc:
            # El mensaje de la excepción puede incluir la URL con credenciales.
            logger.warning("No se pudo leer el feed %s (%s)", _host(url), type(exc).__name__)
            continue

        if getattr(result, "bozo", 0):
            logger.warning("Feed %s con formato irregular", _host(url))

        feeds_data = getattr(result, "feed", {}) or {}
        source = _source(feeds_data.get("title"), _host(url))
        for entry in getattr(result, "entries", []):
            title = (entry.get("title") or "").strip()
            link = (entry.get("link") or "").strip()
            published = _published_utc(entry)
            if not title or not link or published is None:
                continue
            url_del_articulo = http_url(link)
            if not url_del_articulo:
                continue
            articles.append(
                Article(
                    title=title,
                    link=url_del_articulo,
                    published_utc=published,
                    source=source,
                    summary=_entry_summary(entry),
                    image_url=_entry_image(entry),
                )
            )
    return articles
