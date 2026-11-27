from urllib.parse import urlsplit

SUMMARY_LIMIT = 240  # Caracteres del resumen extraído del feed.


def http_url(value: object) -> str | None:
    """Devuelve la URL http(s) si es usable; rechaza credenciales incrustadas."""

    if not isinstance(value, str) or not value.strip():
        return None
    url = value.strip()
    parsed = urlsplit(url)
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.netloc:
        return None
    if parsed.username or parsed.password:
        return None
    return url


def safe_display(url: str | None) -> str:
    """URL segura para logs o dry-run: sin credenciales, query ni fragmento."""

    if not url:
        return ""
    parsed = urlsplit(url)
    try:
        puerto = f":{parsed.port}" if parsed.port else ""
    except ValueError:
        puerto = ""
    return f"{parsed.scheme}://{parsed.hostname or ''}{puerto}{parsed.path}"
