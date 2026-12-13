
#* System commands: help, clear, history, group order.
#/ Системные команды: help, clear, history, порядок групп.

from app.cli.parser import parse_page
from app.cli.registry import REGISTERED, command
from app.config import settings
from app.utils.lines import accent, clear_line, dim, err, head, mixed, plain, seg

GROUP_ORDER = (
    "АККАУНТ",
    "ПОИСК И ДРУЗЬЯ",
    "СООБЩЕНИЯ",
    "ГРУППЫ",
    "БЕЗОПАСНОСТЬ",
    "НАСТРОЙКИ И ТЕМА",
    "СИСТЕМА",
)


@command(
    "help",
    usage="/help [команда]",
    help="Список всех команд или справка по конкретной команде.",
    group="СИСТЕМА",
    auth=False,
    public=True,
)
async def cmd_help(ctx, args):
    if args:
        from app.cli.registry import COMMANDS

        cmd = COMMANDS.get(args[0].lower())
        if cmd is None:
            return [err(f"Команда /{args[0]} не найдена.")]
        return [accent(cmd.usage), plain(cmd.help)]

    groups: dict = {}
    for cmd in REGISTERED:
        groups.setdefault(cmd.group, []).append(cmd)

    lines = [
        head("ДОСТУПНЫЕ КОМАНДЫ"),
        dim("У каждой команды есть подсказка: /команда help"),
        dim(""),
    ]
    for group_name in GROUP_ORDER:
        cmds = groups.get(group_name)
        if not cmds:
            continue
        lines.append(accent(f"  {group_name}"))
        for cmd in cmds:
            lines.append(
                mixed([seg("dim", f"    {cmd.usage}"), seg("plain", f"   {cmd.help}")])
            )

    lines.append(dim(""))
    lines.append(dim("Приглашение меняется вместе с темой: /theme help"))
    return lines


@command(
    "clear",
    aliases=("cls",),
    usage="/clear",
    help="Очищает экран терминала.",
    group="СИСТЕМА",
    auth=False,
    public=True,
)
async def cmd_clear(ctx, args):
    return [clear_line()]


@command(
    "history",
    usage="/history [количество]",
    help="Показывает последние введённые команды (до 20).",
    group="СИСТЕМА",
)
async def cmd_history(ctx, args):
    n = parse_page(args[0]) if args else 10
    n = min(n, settings.hist_len)

    items = await ctx.redis.lrange(f"hist:{ctx.user.id}", 0, n - 1)
    items = list(reversed(items))

    lines = [head(f"ИСТОРИЯ КОМАНД · {len(items)}")]
    if not items:
        lines.append(dim("  История пуста."))
    for i, item in enumerate(items, 1):
        lines.append(
            mixed(
                [
                    seg("dim", f"  {i:>3}"),
                    seg("plain", f"  {item}", raw=True),
                ]
            )
        )
    return lines
