
#* Tests for the /table command and its JSON marker.
#/ Тесты команды /table и её JSON-маркера.

import json

from app.cli.commands.table import TABLE_PREFIX
from app.tests.test_images import _open_chat
from app.tests.test_terminal import run, texts


def _payload(lines):
    for item in lines:
        for span in item.get("seg", []) or []:
            text = span.get("text", "")
            if text.startswith(TABLE_PREFIX):
                return json.loads(text[len(TABLE_PREFIX):])
    return None


async def test_table_sends_json_marker(env):
    first, _ = await _open_chat(env)

    result = await run(first, "/table Имя | Возраст ; Аня | 20 ; Боб | 25")
    rows = _payload(result["lines"])

    assert rows == [["Имя", "Возраст"], ["Аня", "20"], ["Боб", "25"]]


async def test_table_pads_short_rows(env):
    first, _ = await _open_chat(env)

    result = await run(first, "/table A | B | C ; 1 | 2")
    rows = _payload(result["lines"])

    assert rows == [["A", "B", "C"], ["1", "2", ""]]


async def test_table_link_cell_is_kept(env):
    first, _ = await _open_chat(env)

    result = await run(first, "/table Сайт ; [link:https://example.com]")
    rows = _payload(result["lines"])

    assert rows == [["Сайт"], ["[link:https://example.com]"]]


async def test_table_rejects_too_many_columns(env):
    first, _ = await _open_chat(env)

    row = " | ".join(["x"] * 9)
    result = await run(first, f"/table {row} ; {row}")
    assert "колонок" in texts(result["lines"])


async def test_table_rejects_bad_link(env):
    first, _ = await _open_chat(env)

    result = await run(first, "/table URL ; [link:javascript:alert(1)]")
    assert "Некорректная ссылка" in texts(result["lines"])


async def test_table_help_without_args(env):
    first, _ = await _open_chat(env)

    result = await run(first, "/table")
    assert "Пример" in texts(result["lines"])
