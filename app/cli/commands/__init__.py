
#* Importing each submodule registers its commands via the decorator.
#? Импорт каждого подмодуля регистрирует его команды через декоратор.
from app.cli.commands import (  # noqa: F401
    account,
    auth,
    blocks,
    chat,
    friends,
    groups,
    settings,
    system,
    table,
    themes,
)
