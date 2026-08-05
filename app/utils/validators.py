
#* Input validators: nick normalization.
#/ Валидаторы ввода: нормализация ника.

import re

from app.exceptions import CliError


#* Nick: 5..15 chars, lowercase latin, digits, underscore.
#/ Ник: 5..15 символов, строчная латиница, цифры, нижнее подчёркивание.
NICK_RE = re.compile(r"^[a-z0-9_]{5,15}$")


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
            "Требования: 5–15 символов, латиница, цифры или нижнее подчёркивание.",
        )
    return nick


def validate_password(password) -> None:
    if not password or len(password) < 8:
        raise CliError("Пароль слишком короткий. Минимум 8 символов.")
    if len(password) > 128:
        raise CliError("Пароль слишком длинный. Максимум 128 символов.")
