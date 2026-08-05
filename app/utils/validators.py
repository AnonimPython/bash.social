
#* Input validators: nick normalization.
#/ Валидаторы ввода: нормализация ника.

import re

from app.config import settings
from app.exceptions import CliError


#* Nick: lowercase latin, digits, underscore. Bounds come from BS_NICK_MIN/MAX.
#/ Ник: строчная латиница, цифры, нижнее подчёркивание. Границы из BS_NICK_MIN/MAX.
NICK_RE = re.compile(
    rf"^[a-z0-9_]{{{settings.nick_min},{settings.nick_max}}}$"
)


def normalize_nick(raw) -> str | None:
    if not raw:
        return None

    cleaned = str(raw).strip().lower().replace(" ", "_")
    return cleaned if NICK_RE.fullmatch(cleaned) else None


def validate_nick(raw) -> str:
    nick = normalize_nick(raw)
    if nick is None:
        raise CliError(
            "Некорректный ник.",
            f"Требования: {settings.nick_min}–{settings.nick_max} символов, "
            "латиница, цифры или нижнее подчёркивание.",
        )
    return nick


def validate_password(password) -> None:
    if not password or len(password) < settings.password_min:
        raise CliError(
            f"Пароль слишком короткий. Минимум {settings.password_min} символов."
        )
    if len(password) > settings.password_max:
        raise CliError(
            f"Пароль слишком длинный. Максимум {settings.password_max} символов."
        )
