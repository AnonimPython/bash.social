
#* Shared helpers for command handlers.
#/ Общие помощники для обработчиков команд.

from app.utils.lines import dim, err


#* Standard "missing arguments" reply with the command's usage line.
#/ Стандартный ответ «не хватает аргументов» со строкой использования команды.
def usage_hint(ctx) -> list:
    usage = ctx.cmd.usage if ctx.cmd else ""
    return [err("Не хватает аргументов."), dim("Использование: " + usage)]


#* Turns a CliError into a list of output lines (strings become red errors).
#/ Превращает CliError в список строк вывода (строки становятся красными ошибками).
def convert_cli(exc) -> list:
    from app.utils.lines import err as err_line

    return [item if isinstance(item, dict) else err_line(str(item)) for item in exc.items]
