
#* Theme commands: set, list.
#/ Команды тем: установить, список.

from app.cli.registry import command
from app.cli.theme_meta import THEMES, theme_desc, theme_exists
from app.exceptions import CliError
from app.i18n import t
from app.models.user import User
from app.utils.lines import accent, dim, head, mixed, ok, plain, seg


@command(
    "theme",
    usage="/theme [имя]",
    help="Просмотр и смена темы терминала. /theme help · /theme ls — список всех тем.",
    group="НАСТРОЙКИ И ТЕМА",
    self_help=True,
)
async def cmd_theme(ctx, args):
    if not args:
        return [
            mixed([seg("plain", "Текущая тема: "), seg("accent", ctx.user.theme)]),
            dim("Список тем: /theme help · Сменить: /theme <имя>"),
        ]

    name = args[0].strip().lower()
    if name in ("help", "list", "ls"):
        lines = [head(f"ТЕМЫ · всего {len(THEMES)}")]
        for theme_name, label, description in THEMES:
            marker = " *" if theme_name == ctx.user.theme else ""
            lines.append(
                mixed(
                    [
                        seg("accent", f"  {theme_name}"),
                        seg("plain", f" — {label}"),
                        seg("dim", f" — {t(description)}{marker}"),
                    ]
                )
            )
        lines.append(dim("Сменить: /theme <имя>"))
        return lines

    if not theme_exists(name):
        raise CliError(f"Темы «{name}» нет.", "Список тем: /theme help")

    async with ctx.open_db() as db:
        user = await db.get(User, ctx.user.id)
        user.theme = name
        await db.commit()

    ctx.theme = name
    ctx.user.theme = name
    return [ok(f"Тема обновлена: {theme_desc(name)}")]
