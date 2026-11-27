import argparse
import logging
from datetime import datetime, timezone

from .config import Config, load_environment
from .fetcher import fetch
from .formatter import format_messages
from .notifiers import get_notifiers
from .select import select
from .utils import safe_display

logger = logging.getLogger("tech_news_daily")


def _consola(texto: str) -> str:
    """Solo para imprimir: evita fallos en consolas Windows cp1252."""

    return texto.encode("cp1252", errors="replace").decode("cp1252")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Resumen diario de noticias tech")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="imprime los mensajes sin enviarlos por Telegram",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    config = Config.from_env(load_environment())
    now = datetime.now(timezone.utc)

    articulos = fetch(config.feeds)
    seleccionados = select(
        articulos,
        now=now,
        lookback_hours=config.lookback_hours,
        max_items=config.max_items,
    )
    mensajes = format_messages(seleccionados, date=now)

    if not mensajes:
        logger.info("No hay noticias nuevas en las últimas %s horas", config.lookback_hours)
        return

    if args.dry_run:
        for mensaje in mensajes:
            if mensaje.image_url:
                print(f"[foto] {safe_display(mensaje.image_url)}")
            print(_consola(mensaje.text))
            print("-" * 40)
        return

    for notificador in get_notifiers(config.notifiers, config):
        for mensaje in mensajes:
            notificador.send(mensaje)
        logger.info("Enviados %s mensaje(s) por %s", len(mensajes), type(notificador).__name__)


if __name__ == "__main__":
    main()
