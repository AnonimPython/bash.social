
#* Settings command: show, set, security.
#/ Команда настроек: показать, изменить, безопасность.

from app.cli.commands.account import cmd_security
from app.cli.helpers import usage_hint
from app.cli.registry import command
from app.services import settings_service
from app.utils.lines import accent, dim, err, head, mixed, ok, plain, seg


@command(
    "settings",
    usage="/settings [set <ключ> <значение> | security]",
    help="Настройки аккаунта. /settings set allow_messages friends · /settings security.",
    group="НАСТРОЙКИ И ТЕМА",
    self_help=True,
)
async def cmd_settings(ctx, args):
    if not args:
        return await show_settings(ctx)

    sub = args[0]
    if sub == "help":
        return settings_help()
    if sub == "security":
        return await cmd_security(ctx, [])
    if sub == "set":
        if len(args) < 3:
            return usage_hint(ctx)
        key, value = args[1], " ".join(args[2:]).strip()
        async with ctx.open_db() as db:
            from app.models.user import User

            user = await db.get(User, ctx.user.id)
            updated = await settings_service.set_setting(db, user, key, value)
        #* Rebind the context user so the response reflects the fresh value.
        #? Перепривязываем контекстного пользователя, чтобы ответ был актуальным.
        ctx.user = user
        if key == "lang":
            ctx.lang = value
        return [ok(f"Настройка обновлена: {updated}")]

    return [
        err(f"Неизвестная подкоманда /settings {sub}"),
        dim("Подкоманды: set · security · help"),
    ]


async def show_settings(ctx) -> list:
    values = await settings_service.get_settings(ctx.user)
    return [
        head("НАСТРОЙКИ"),
        mixed(
            [
                seg("plain", "  allow_messages = "),
                seg("accent", values["allow_messages"]),
                seg("dim", "   # кто может писать тебе: everyone | friends | nobody"),
            ]
        ),
        mixed(
            [
                seg("plain", "  allow_invites  = "),
                seg("accent", values["allow_invites"]),
                seg("dim", "   # можно ли приглашать тебя в группы: on | off"),
            ]
        ),
        mixed(
            [
                seg("plain", "  lang           = "),
                seg("accent", values["lang"]),
                seg("dim", "   # язык интерфейса: ru | en"),
            ]
        ),
        mixed(
            [
                seg("plain", "  notifications  = "),
                seg("accent", values["notifications"]),
                seg("dim", "   # живые уведомления о сообщениях: on | off"),
            ]
        ),
        dim("  Изменить: /settings set <ключ> <значение>"),
        dim("  Безопасность: /settings security · Язык: /language"),
    ]


def settings_help() -> list:
    return [
        head("НАСТРОЙКИ — СПРАВКА"),
        plain("  allow_messages  — everyone | friends | nobody"),
        plain("  allow_invites   — on | off"),
        plain("  lang            — ru | en"),
        plain("  notifications   — on | off (живые уведомления о сообщениях)"),
        dim("  Пример: /settings set allow_invites off"),
        dim("  Состояние безопасности: /settings security"),
    ]
