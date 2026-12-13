
#* /table sends a small text table to the current chat.
#/ /table отправляет небольшую текстовую таблицу в текущий чат.

import json
import re

from app.cli.commands.chat import send_text
from app.cli.helpers import convert_cli
from app.cli.registry import command
from app.config import settings
from app.exceptions import CliError
from app.security.sanitize import sanitize_text
from app.utils.lines import dim, head, plain

#* Marker understood by terminal.js. The payload is compact JSON: rows of cells.
#/ Маркер, который понимает terminal.js. Полезная нагрузка — компактный JSON: строки ячеек.
TABLE_PREFIX = "[table] "

#* A link must occupy the whole cell, e.g. [link:https://example.com].
#/ Ссылка должна занимать всю ячейку, например [link:https://example.com].
LINK_RE = re.compile(r"^\[link:(https?://[^\s\]]+)\]$", re.IGNORECASE)


def _table_help() -> list:
    return [
        head("ТАБЛИЦА"),
        plain("Первая строка — заголовок. Строки через ; , ячейки через |."),
        plain("Пример:"),
        plain("/table Имя | Возраст ; Аня | 20 ; Боб | 25"),
        dim("Ссылка в ячейке: /table Сайт ; [link:https://example.com]"),
        dim(
            f"Лимиты: до {settings.table_max_cols} колонок, "
            f"{settings.table_max_rows} строк, {settings.table_cell_max} символов."
        ),
    ]


def _build_table(raw: str) -> str:
    #* Split into rows by ";" and into cells by "|", then pad short rows.
    #/ Делим на строки по ";", на ячейки по "|", короткие строки дополняем.
    rows: list[list[str]] = []
    for chunk in raw.split(";"):
        if not chunk.strip():
            continue
        cells = [sanitize_text(cell.strip()) for cell in chunk.split("|")]
        if len(cells) == 1 and not cells[0]:
            continue
        rows.append(cells)

    if len(rows) < 2:
        raise CliError("Нужен заголовок и хотя бы одна строка.")
    if len(rows) > settings.table_max_rows:
        raise CliError(
            f"Слишком много строк: максимум {settings.table_max_rows}."
        )

    cols = max(len(row) for row in rows)
    if cols > settings.table_max_cols:
        raise CliError(
            f"Слишком много колонок: максимум {settings.table_max_cols}."
        )

    for row in rows:
        row.extend([""] * (cols - len(row)))
        for cell in row:
            if cell.lower().startswith("[link:"):
                if not LINK_RE.fullmatch(cell):
                    raise CliError("Некорректная ссылка. Формат: [link:https://...]")
                limit = settings.table_link_max
            else:
                limit = settings.table_cell_max
            if len(cell) > limit:
                raise CliError(f"Ячейка слишком длинная: максимум {limit} символов.")

    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    if len(TABLE_PREFIX) + len(payload) > settings.max_msg:
        raise CliError("Таблица слишком большая.")
    return payload


@command(
    "table",
    usage="/table <заголовки> ; <строка> ; ...",
    help="Отправляет таблицу в текущий чат. Ячейки через |, строки через ;. Ссылка в ячейке: [link:https://...]",
    group="СООБЩЕНИЯ",
)
async def cmd_table(ctx, args):
    if not args:
        return _table_help()

    try:
        payload = _build_table(" ".join(args))
    except CliError as exc:
        return convert_cli(exc)

    return await send_text(ctx, TABLE_PREFIX + payload)
