from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import feedparser
import pytest

from tech_news_daily import fetcher as fetcher_mod
from tech_news_daily.fetcher import fetch

FIXTURES = Path(__file__).parent / "fixtures"


def download_from(filename):
    xml = (FIXTURES / filename).read_bytes()
    return lambda url, timeout: xml


def test_debe_descargar_con_timeout_y_normalizar_las_fechas():
    vistos = []

    def download(url, timeout):
        vistos.append((url, timeout))
        return (FIXTURES / "sample_rss.xml").read_bytes()

    articles = fetch(["https://example.com/rss"], download=download)

    assert vistos == [("https://example.com/rss", 15)]
    assert len(articles) == 2
    assert articles[0].title == "AI Is Giving Optical Computing Another Shot"
    assert articles[0].link == "https://spectrum.ieee.org/optical-computing-ai"
    assert articles[0].published_utc == datetime(2026, 11, 18, 6, 0, tzinfo=timezone.utc)
    assert articles[0].source == "IEEE Spectrum"


def test_debe_ignorar_entradas_sin_fecha():
    articles = fetch(["https://example.com/rss"], download=download_from("sample_rss.xml"))

    assert all(article.title != "Sin fecha" for article in articles)


def test_debe_ignorar_enlaces_que_no_sean_http():
    articles = fetch(["https://example.com/rss"], download=download_from("sample_rss.xml"))

    assert all(article.link.startswith(("http://", "https://")) for article in articles)


def test_debe_leer_un_feed_atom():
    articles = fetch(["https://example.com/atom"], download=download_from("sample_atom.xml"))

    assert len(articles) == 1
    assert articles[0].title == "Noticia Atom"
    assert articles[0].link == "https://www.theverge.com/noticia-atom"
    assert articles[0].published_utc == datetime(2026, 11, 18, 7, 30, tzinfo=timezone.utc)
    assert articles[0].source == "The Verge"


def test_debe_ignorar_una_fecha_invalida_sin_romper_el_job():
    raro = SimpleNamespace(
        bozo=0,
        feed={"title": "Raro"},
        entries=[
            {
                "title": "Fecha imposible",
                "link": "https://example.com/raro",
                "published_parsed": (2026, 99, 1, 0, 0, 0, 0, 0, 0),
            }
        ],
    )

    assert fetch(["raro"], parse=lambda _: raro, download=lambda url, timeout: b"") == []


def test_debe_seguir_con_los_demas_feeds_si_uno_falla():
    def download(url, timeout):
        if url == "roto":
            raise RuntimeError("sin conexión")
        return (FIXTURES / "sample_rss.xml").read_bytes()

    articles = fetch(["roto", "bueno"], download=download)

    assert len(articles) == 2


def test_no_debe_mostrar_credenciales_de_la_url_en_los_logs(caplog):
    def download(url, timeout):
        raise RuntimeError("sin conexión")

    fetch(["https://usuario:secreto@example.com/rss"], download=download)

    assert "secreto" not in caplog.text
    assert "example.com" in caplog.text


def test_no_debe_mostrar_credenciales_del_mensaje_de_la_excepcion(caplog):
    def download(url, timeout):
        raise RuntimeError("fallo al abrir https://usuario:secreto@example.com/rss")

    fetch(["https://usuario:secreto@example.com/rss"], download=download)

    assert "secreto" not in caplog.text
    assert "example.com" in caplog.text


def test_debe_extraer_resumen_limpio_y_thumbnail():
    articulos = fetch(["https://media.example/rss"], download=download_from("sample_media.xml"))

    assert articulos[0].summary == "Un resumen claro con & entidades."
    assert articulos[0].image_url == "https://media.example/thumb.jpg"


def test_debe_usar_enclosure_de_imagen_si_no_hay_thumbnail():
    articulos = fetch(["https://media.example/rss"], download=download_from("sample_media.xml"))

    assert articulos[1].summary == "Sin thumbnail."
    assert articulos[1].image_url == "https://media.example/portada.jpg"


def test_debe_buscar_la_imagen_dentro_del_resumen():
    articulos = fetch(["https://media.example/rss"], download=download_from("sample_media.xml"))

    assert articulos[2].image_url == "https://media.example/dentro.jpg"


def test_debe_ignorar_imagenes_que_no_sean_http():
    articulos = fetch(["https://media.example/rss"], download=download_from("sample_media.xml"))

    assert articulos[3].image_url is None


def test_debe_dejar_resumen_vacio_si_el_feed_no_lo_trae():
    articulos = fetch(["https://media.example/rss"], download=download_from("sample_media.xml"))

    assert articulos[4].summary == ""
    assert articulos[4].image_url is None


def test_debe_recortar_un_resumen_largo():
    entry = {
        "title": "Largo",
        "link": "https://media.example/largo",
        "published_parsed": (2026, 11, 18, 6, 0, 0, 0, 0, 0),
        "summary": "palabra " * 100,
    }
    raro = SimpleNamespace(bozo=0, feed={"title": "Media"}, entries=[entry])

    articulos = fetch(["raro"], parse=lambda _: raro, download=lambda url, timeout: b"")

    assert len(articulos[0].summary) == 240
    assert articulos[0].summary.endswith("…")


def test_debe_acotar_el_nombre_de_la_fuente():
    entrada = {
        "title": "Noticia",
        "link": "https://example.com/noticia",
        "published_parsed": (2026, 11, 18, 6, 0, 0, 0, 0, 0),
    }
    raro = SimpleNamespace(bozo=0, feed={"title": "F" * 5000}, entries=[entrada])

    articulos = fetch(["raro"], parse=lambda _: raro, download=lambda url, timeout: b"")

    assert articulos[0].source == "F" * 80


class FakeHttpResponse:
    def __init__(self, body, url):
        self.body = body
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def geturl(self):
        return self.url

    def read(self, amount=-1):
        return self.body if amount < 0 else self.body[:amount]


def test_debe_rechazar_una_descarga_demasiado_grande(monkeypatch):
    class Opener:
        def open(self, request, timeout=None):
            return FakeHttpResponse(
                b"x" * (fetcher_mod.MAX_FEED_BYTES + 1), "https://example.com/rss"
            )

    monkeypatch.setattr(fetcher_mod, "build_opener", lambda *args: Opener())
    monkeypatch.setattr(fetcher_mod, "_validate_feed_url", lambda url: None)

    with pytest.raises(ValueError, match="grande"):
        fetcher_mod._download("https://example.com/rss")


def test_debe_rechazar_feeds_en_direcciones_privadas():
    for url in (
        "http://127.0.0.1/feed",
        "http://169.254.169.254/latest/meta-data",
        "http://[::1]/feed",
    ):
        with pytest.raises(ValueError, match="no pública"):
            fetcher_mod._validate_feed_url(url)


def test_debe_rechazar_una_redireccion_a_una_direccion_privada():
    manejador = fetcher_mod._SafeRedirect()

    with pytest.raises(ValueError, match="no pública"):
        manejador.redirect_request(None, None, 302, "Found", {}, "http://127.0.0.1/feed")


def test_un_feed_malformado_no_genera_articulos():
    assert fetch(["roto"], download=lambda url, timeout: b"esto no es xml") == []
