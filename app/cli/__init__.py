
#* CLI facade: context, dispatcher, command registration.
#/ Фасад CLI: контекст, диспетчер, регистрация команд.

from app.cli import commands as _commands  # noqa: F401  (регистрирует все команды)
from app.cli.context import TermContext  # noqa: F401
from app.cli.dispatcher import dispatch  # noqa: F401
from app.cli.parser import parse_page, split_args, split_command, strip_quotes
from app.cli.registry import COMMANDS, REGISTERED, command

#* CLI facade. Importing this package wires up every command handler.
#? Фасад CLI. Импорт пакета подключает все обработчики команд.
