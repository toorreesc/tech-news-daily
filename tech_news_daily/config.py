import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping

from .select import DEFAULT_MAX_ITEMS

DEFAULT_FEEDS = (
    "https://spectrum.ieee.org/feeds/feed.rss",
    "https://feeds.arstechnica.com/arstechnica/index",
    "https://www.theverge.com/rss/index.xml",
)
DEFAULT_NOTIFIERS = ("telegram",)


def _csv(value: str | None) -> tuple[str, ...]:
    if not value:
        return ()
    return tuple(part.strip() for part in value.split(",") if part.strip())


def _positive_int(env: Mapping[str, str], name: str, default: int) -> int:
    try:
        value = int(env.get(name, str(default)))
    except (TypeError, ValueError):
        raise ValueError(f"{name} debe ser un entero positivo") from None
    if value <= 0:
        raise ValueError(f"{name} debe ser un entero positivo")
    return value


def _validate_feeds(feeds: tuple[str, ...]) -> tuple[str, ...]:
    for url in feeds:
        if not url.lower().startswith(("http://", "https://")):
            raise ValueError("FEEDS solo admite URLs http o https")
    return feeds


def _read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_environment(path: str | Path = ".env") -> dict[str, str]:
    """Combina un archivo .env con las variables reales; estas últimas ganan."""

    env = _read_dotenv(Path(path))
    env.update(os.environ)
    return env


@dataclass(frozen=True)
class Config:
    feeds: tuple[str, ...] = DEFAULT_FEEDS
    lookback_hours: int = 26
    max_items: int = DEFAULT_MAX_ITEMS
    notifiers: tuple[str, ...] = DEFAULT_NOTIFIERS
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> "Config":
        env = os.environ if env is None else env
        return cls(
            feeds=_validate_feeds(_csv(env.get("FEEDS")) or DEFAULT_FEEDS),
            lookback_hours=_positive_int(env, "LOOKBACK_HOURS", 26),
            max_items=_positive_int(env, "MAX_ITEMS", DEFAULT_MAX_ITEMS),
            notifiers=_csv(env.get("NOTIFIERS")) or DEFAULT_NOTIFIERS,
            telegram_bot_token=env.get("TELEGRAM_BOT_TOKEN", ""),
            telegram_chat_id=env.get("TELEGRAM_CHAT_ID", ""),
        )
