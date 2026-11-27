from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Article:
    """Noticia ya normalizada, con fecha siempre en UTC."""

    title: str
    link: str
    published_utc: datetime
    source: str
    summary: str = ""
    image_url: str | None = None

    def __post_init__(self) -> None:
        if self.published_utc.tzinfo is None or self.published_utc.utcoffset() is None:
            raise ValueError("published_utc debe ser consciente de timezone (UTC)")


@dataclass(frozen=True)
class OutgoingMessage:
    """Mensaje listo para un notificador; opcionalmente lleva una foto."""

    text: str
    image_url: str | None = None
