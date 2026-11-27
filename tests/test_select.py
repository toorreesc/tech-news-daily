from datetime import datetime, timedelta, timezone

from tech_news_daily.models import Article
from tech_news_daily.select import select

NOW = datetime(2026, 11, 18, 8, 0, tzinfo=timezone.utc)


def article(title, minutes_ago=0, link=None, source="IEEE Spectrum"):
    return Article(
        title=title,
        link=link or f"https://example.com/{title}",
        published_utc=NOW - timedelta(minutes=minutes_ago),
        source=source,
    )


def test_debe_descartar_articulos_mas_antiguos_que_la_ventana():
    result = select(
        [article("reciente", minutes_ago=60), article("viejo", minutes_ago=27 * 60)],
        now=NOW,
        lookback_hours=26,
    )

    assert [item.title for item in result] == ["reciente"]


def test_debe_incluir_un_articulo_justo_en_el_limite():
    result = select([article("limite", minutes_ago=26 * 60)], now=NOW, lookback_hours=26)

    assert [item.title for item in result] == ["limite"]


def test_debe_rechazar_fechas_futuras_claramente_fuera_de_sincronizacion():
    futuro = article("futuro", minutes_ago=-60)

    assert select([futuro], now=NOW) == []


def test_debe_aceptar_pequeno_desfase_de_reloj():
    desfasado = article("desfasado", minutes_ago=-2)

    assert [item.title for item in select([desfasado], now=NOW)] == ["desfasado"]


def test_debe_deduplicar_por_link_conservando_el_mas_reciente():
    duplicados = [
        article("antigua", minutes_ago=120, link="https://example.com/mismo"),
        article("reciente", minutes_ago=30, link="https://example.com/mismo"),
    ]

    result = select(duplicados, now=NOW)

    assert [item.title for item in result] == ["reciente"]


def test_debe_ordenar_por_fecha_y_aplicar_el_limite():
    articulos = [
        article("tercero", minutes_ago=10),
        article("primero", minutes_ago=120),
        article("segundo", minutes_ago=60),
    ]

    result = select(articulos, now=NOW, max_items=2)

    assert [item.title for item in result] == ["tercero", "segundo"]


def test_el_limite_por_defecto_es_5_articulos():
    articulos = [article(f"noticia-{i}", minutes_ago=i) for i in range(8)]

    assert len(select(articulos, now=NOW)) == 5


def test_la_ventana_por_defecto_es_26_horas():
    assert select([article("dentro", minutes_ago=25 * 60)], now=NOW)
    assert select([article("fuera", minutes_ago=27 * 60)], now=NOW) == []
