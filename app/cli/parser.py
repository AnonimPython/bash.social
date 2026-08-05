
#* Command line parsing: split, quotes, pages.
#/ Разбор командной строки: split, кавычки, страницы.

import shlex


#* Splits a raw line into (command_name, rest). Returns (None, rest) for plain text.
#/ Разбирает строку на (имя_команды, остаток). Для обычного текста вернёт (None, остаток).
def split_command(raw: str):
    stripped = raw.strip()
    if not stripped:
        return None, ""

    if stripped.startswith("/"):
        parts = stripped[1:].split(None, 1)
        name = parts[0].lower()
        rest = parts[1] if len(parts) > 1 else ""
        return name, rest

    return None, stripped


#* Word splitting that respects quotes, so /msg "hi there" keeps the space.
#/ Разбивка по словам с учётом кавычек: /msg "hi there" сохранит пробел.
def split_args(rest: str) -> list[str]:
    try:
        return shlex.split(rest)
    except ValueError:
        return rest.split()


#* Removes one wrapping quote pair if present.
#/ Снимает одну пару обрамляющих кавычек, если они есть.
def strip_quotes(text: str) -> str:
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def parse_page(token) -> int:
    try:
        page = int(token)
        return page if page >= 1 else 1
    except (TypeError, ValueError):
        return 1
