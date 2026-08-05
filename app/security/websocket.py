
#* WebSocket guards: origin check and payload limits.
#/ Защита WebSocket: проверка Origin и лимиты сообщений.

from urllib.parse import urlparse

#* WebSocket handshake guards: origin validation and payload size checks.
#/ Защита хендшейка вебсокета: проверка origin и размера сообщений.


def origin_is_allowed(websocket, allowed_origins: str = "") -> bool:
    """Compare the Origin header against the configured allow-list (default:
    same-host, localhost and 127.0.0.1). Missing Origin is allowed so that
    non-browser clients keep working.
    / Сравнивает заголовок Origin с белым списком (по умолчанию: тот же хост,
    localhost и 127.0.0.1). Отсутствие Origin разрешено, чтобы работали
    не-браузерные клиенты.
    """
    origin = websocket.headers.get("origin")
    if not origin:
        return True
    try:
        host = (urlparse(origin).hostname or "").lower()
    except ValueError:
        return False
    if not host:
        return False
    if allowed_origins:
        allowed = {h.strip().lower() for h in allowed_origins.split(",") if h.strip()}
        return host in allowed
    request_host = (websocket.headers.get("host") or "").split(":")[0].strip().lower()
    return host == request_host or host in ("localhost", "127.0.0.1")


def payload_too_big(raw: str, limit: int) -> bool:
    return len(raw or "") > limit
