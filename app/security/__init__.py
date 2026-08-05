
#* Security facade: crypto primitives, HTTP hardening, input sanitizing and
#* websocket guards. Everything security-related lives under app/security/.
#/ Фасад безопасности: криптопримитивы, ужесточение HTTP, санитизация ввода
#/ и защита вебсокета. Всё, что связано с безопасностью, живёт в app/security/.

from app.security.crypto import (
    decrypt_text,
    encrypt_text,
    hash_password,
    new_session_token,
    new_slug,
    verify_password,
)
from app.security.middleware import SecurityHeadersMiddleware
from app.security.sanitize import sanitize_text
from app.security.websocket import origin_is_allowed, payload_too_big

__all__ = [
    "hash_password",
    "new_session_token",
    "new_slug",
    "verify_password",
    "encrypt_text",
    "decrypt_text",
    "SecurityHeadersMiddleware",
    "sanitize_text",
    "origin_is_allowed",
    "payload_too_big",
]
