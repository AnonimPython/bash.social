
#* Command registry and the @command decorator.
#/ Реестр команд и декоратор @command.

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Awaitable, Callable, Optional

#* Handler contract: receives context and positional args, returns output lines.
#? Контракт обработчика: получает контекст и позиционные аргументы, возвращает строки вывода.
CommandHandler = Callable[["TermContext", list[str]], Awaitable[list]]


@dataclass
class Command:
    name: str
    handler: CommandHandler
    usage: str = ""
    help: str = ""
    group: str = "СИСТЕМА"
    aliases: tuple = ()
    auth: bool = True
    public: bool = False
    self_help: bool = False


#* name -> Command, aliases included so /whois and /whoisuser hit the same handler.
#/ имя -> Command, с алиасами: /whois и /whoisuser бьют в один обработчик.
COMMANDS: dict[str, Command] = {}

#* Canonical registration order, used by /help and /api/commands.
#/ Канонический порядок регистрации, используется в /help и /api/commands.
REGISTERED: list[Command] = []


def command(
    name: str,
    *,
    usage: str = "",
    help: str = "",
    group: str = "СИСТЕМА",
    aliases: tuple = (),
    auth: bool = True,
    public: bool = False,
    self_help: bool = False,
):
    def decorator(fn: CommandHandler):
        cmd = Command(
            name=name,
            handler=fn,
            usage=usage,
            help=help,
            group=group,
            aliases=aliases,
            auth=auth,
            public=public,
            self_help=self_help,
        )
        REGISTERED.append(cmd)
        COMMANDS[name] = cmd
        for alias in aliases:
            COMMANDS[alias] = cmd
        return fn

    return decorator
