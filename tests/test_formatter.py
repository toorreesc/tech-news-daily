from datetime import datetime, timezone

import pytest

from tech_news_daily.formatter import format_messages
from tech_news_daily.models import Article

NOW = datetime(2026, 11, 18, 8, 0, tzinfo=timezone.utc)


def article(title, index=0, summary="", image_url=None):
    return Article(
        title=title,
        link=f"https://example.com/{index}",
        published_utc=NOW,
        source="IEEE Spectrum",
        summary=summary,
        image_url=image_url,
    )


def textos(mensajes):
    return [mensaje.text for mensaje in mensajes]


def test_debe_devolver_lista_vacia_sin_articulos():
    assert format_messages([], date=NOW) == []


def test_debe_incluir_cabecera_titulo_fuente_y_enlace():
    mensajes = format_messages([article("Una noticia")], date=NOW)

    assert textos(mensajes) == [
        "Tech News · 18-11\n\n"
        "• Una noticia — IEEE Spectrum\n"
        "https://example.com/0"
    ]


def test_debe_mostrar_el_resumen_entre_la_fuente_y_el_enlace():
    articulo = article("Una noticia", summary="Un resumen claro con & entidades.")

    texto = textos(format_messages([articulo], date=NOW))[0]

    assert "• Una noticia — IEEE Spectrum\n" in texto
    assert "Un resumen claro con & entidades.\n" in texto
    assert texto.endswith("https://example.com/0")


def test_debe_recortar_el_resumen_sin_tocar_el_enlace():
    articulo = article("Corta", summary="Resumen " * 200)

    texto = textos(format_messages([articulo], date=NOW, max_length=400))[0]

    assert "…" in texto
    assert articulo.link in texto
    assert len(texto) <= 400


def test_no_debe_coercer_caracteres_para_telegram():
    articulo = article("Noticia con acentos: café", summary="Resumen con café 😀")

    texto = textos(format_messages([articulo], date=NOW))[0]

    assert "café" in texto
    assert "😀" in texto


def test_debe_dividir_en_mensajes_que_no_excedan_el_limite():
    articulos = [article(f"Noticia {i}", i) for i in range(12)]

    mensajes = format_messages(articulos, date=NOW, max_length=150)

    assert len(mensajes) > 1
    assert all(len(mensaje.text) <= 150 for mensaje in mensajes)
    unido = "\n\n".join(textos(mensajes))
    assert all(noticias.link in unido for noticias in articulos)
    assert sum("Tech News ·" in texto for texto in textos(mensajes)) == 1


def test_debe_colocar_en_mensaje_sin_cabecera_un_articulo_que_no_cabe_con_ella():
    corto = Article(
        title="Uno",
        link="https://a/" + "x" * 8,
        published_utc=NOW,
        source="F",
    )
    largo = Article(
        title="Dos",
        link="https://b/" + "y" * 40,
        published_utc=NOW,
        source="F",
    )

    mensajes = format_messages([corto, largo], date=NOW, max_length=70)

    assert len(mensajes) == 2
    assert all(len(mensaje.text) <= 70 for mensaje in mensajes)
    assert sum("Tech News ·" in texto for texto in textos(mensajes)) == 1
    assert largo.link in mensajes[1].text


def test_debe_rechazar_un_enlace_que_no_cabe_en_el_limite():
    imposible = Article(
        title="Corta",
        link="https://example.com/" + "x" * 200,
        published_utc=NOW,
        source="IEEE Spectrum",
    )

    with pytest.raises(ValueError, match="max_length"):
        format_messages([imposible], date=NOW, max_length=100)


def test_debe_truncar_el_titulo_conservando_el_enlace():
    largo = article("T" * 400, index=7)

    mensajes = format_messages([largo], date=NOW, max_length=100)

    assert len(mensajes) == 1
    assert len(mensajes[0].text) <= 100
    assert "https://example.com/7" in mensajes[0].text
    assert "…" in mensajes[0].text


def test_debe_enviar_como_foto_solo_la_primera_noticia_con_imagen():
    articulos = [
        article("Uno", 1, image_url="https://img.example/uno.jpg"),
        article("Dos", 2, image_url="https://img.example/dos.jpg"),
        article("Tres", 3),
    ]

    mensajes = format_messages(articulos, date=NOW)

    assert sum(mensaje.image_url is not None for mensaje in mensajes) == 1
    assert mensajes[0].image_url == "https://img.example/uno.jpg"
    unido = "\n\n".join(textos(mensajes))
    assert all(noticia.link in unido for noticia in articulos)
    assert sum("Tech News ·" in texto for texto in textos(mensajes)) == 1


def test_debe_dejar_la_cabecera_en_el_primer_mensaje_si_la_foto_va_despues():
    articulos = [
        article("Uno", 1),
        article("Dos", 2, image_url="https://img.example/dos.jpg"),
    ]

    mensajes = format_messages(articulos, date=NOW)

    assert "Tech News ·" in mensajes[0].text
    assert "Tech News ·" not in mensajes[1].text
    assert mensajes[1].image_url == "https://img.example/dos.jpg"


def test_el_caption_de_la_foto_no_debe_superar_1024_caracteres():
    imposible = Article(
        title="T" * 5000,
        link="https://example.com/foto",
        published_utc=NOW,
        source="Fuente",
        summary="S" * 5000,
        image_url="https://img.example/foto.jpg",
    )

    mensajes = format_messages([imposible], date=NOW)

    assert len(mensajes) == 1
    assert mensajes[0].image_url == "https://img.example/foto.jpg"
    assert len(mensajes[0].text) <= 1024
    assert imposible.link in mensajes[0].text
