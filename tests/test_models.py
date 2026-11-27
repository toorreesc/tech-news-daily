from datetime import datetime, timezone

import pytest

from tech_news_daily.models import Article, OutgoingMessage


def test_debe_rechazar_fechas_naive():
    with pytest.raises(ValueError, match="timezone"):
        Article(
            title="Noticia",
            link="https://example.com/noticia",
            published_utc=datetime(2026, 11, 18, 8, 0),
            source="Fuente",
        )


def test_articulo_tiene_resumen_e_imagen_opcionales():
    articulo = Article(
        title="Noticia",
        link="https://example.com/noticia",
        published_utc=datetime(2026, 11, 18, 8, 0, tzinfo=timezone.utc),
        source="Fuente",
    )

    assert articulo.summary == ""
    assert articulo.image_url is None


def test_mensaje_saliente_puede_llevar_imagen():
    mensaje = OutgoingMessage("Texto del resumen", "https://example.com/foto.jpg")

    assert mensaje.text == "Texto del resumen"
    assert mensaje.image_url == "https://example.com/foto.jpg"
