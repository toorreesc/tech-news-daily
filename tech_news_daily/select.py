from datetime import datetime, timedelta
from typing import Iterable

from .models import Article

DEFAULT_LOOKBACK_HOURS = 26
DEFAULT_MAX_ITEMS = 5
FUTURE_TOLERANCE = timedelta(minutes=5)


def select(
    articles: Iterable[Article],
    *,
    now: datetime,
    lookback_hours: int = DEFAULT_LOOKBACK_HOURS,
    max_items: int = DEFAULT_MAX_ITEMS,
) -> list[Article]:
    """Filtra por fecha, elimina duplicados por enlace y limita la cantidad."""

    cutoff = now - timedelta(hours=lookback_hours)
    latest_allowed = now + FUTURE_TOLERANCE
    seen: set[str] = set()
    selected: list[Article] = []

    for article in sorted(articles, key=lambda item: item.published_utc, reverse=True):
        if not (cutoff <= article.published_utc <= latest_allowed):
            continue
        if article.link in seen:
            continue
        seen.add(article.link)
        selected.append(article)
        if len(selected) == max_items:
            break

    return selected
