
#* Account commands: security, language, deletion.
#/ Команды аккаунта: безопасность, язык, удаление.

from app.cli import confirm
from app.cli.registry import command
from app.exceptions import CliError
from app.services import account_service, settings_service
from app.utils.lines import dim, err, head, mixed, ok, plain, seg

#* Language names shown by /language.
#/ Названия языков, показываемые командой /language.
_LANG_NAMES = {"ru": "Русский", "en": "English"}

#* Nick aliases that map onto a language code.
#/ Псевдонимы, которые сопоставляются с кодом языка.
_LANG_ALIASES = {
    "ru": ("ru", "russian", "русский", "россия"),
    "en": ("en", "english", "английский"),
}


#* Resolves any alias ("russian", "русский"...) to a language code.
#/ Сопоставляет любой псевдоним ("russian", "русский"...) с кодом языка.
def _resolve_lang(value: str) -> str | None:
    v = value.strip().lower()
    for code, aliases in _LANG_ALIASES.items():
        if v in aliases:
            return code
    return None


@command(
    "delete_account",
    usage="/delete_account",
    help="Удаляет аккаунт навсегда (с подтверждением /y или /n).",
    group="БЕЗОПАСНОСТЬ",
)
async def cmd_delete_account(ctx, args):
    #* Ask for a real confirmation; the choice is only valid for a short time.
    #/ Требуем настоящее подтверждение; выбор действует недолго.
    await confirm.request(ctx.redis, ctx.user.id, "delete_account")

    return [
        err("ВНИМАНИЕ! Удаление аккаунта нельзя отменить."),
        err("Все сообщения, друзья и группы будут удалены навсегда."),
        err("Подтверди: /y — удалить аккаунт · /n — отмена"),
    ]


@command(
    "security",
    aliases=("sec",),
    usage="/security",
    help="Состояние безопасности аккаунта: шифрование, сессии, язык.",
    group="БЕЗОПАСНОСТЬ",
)
async def cmd_security(ctx, args):
    async with ctx.open_db() as db:
        from app.models.user import User

        user = await db.get(User, ctx.user.id)

    sessions = await ctx.redis.llen(f"user_sess:{user.id}")

    return [
        head("БЕЗОПАСНОСТЬ"),
        mixed(
            [
                seg("dim", "  шифрование сообщений: "),
                seg("accent", "включено"),
                seg("plain", "   (Fernet / AES-128)"),
            ]
        ),
        mixed([seg("dim", "  пароль: "), seg("plain", "argon2")]),
        mixed([seg("dim", "  активных сессий: "), seg("plain", str(sessions))]),
        mixed([seg("dim", "  язык интерфейса: "), seg("plain", user.lang)]),
        dim("  Удалить аккаунт: /delete_account"),
    ]


#* No argument lists the available languages; with one, switches to it.
#/ Без аргумента показывает список языков; с аргументом — переключает на него.
@command(
    "language",
    aliases=("lang",),
    usage="/language [язык]",
    help="Меняет язык интерфейса. Без аргумента показывает список языков.",
    group="НАСТРОЙКИ И ТЕМА",
)
async def cmd_language(ctx, args):
    if not args:
        current = ctx.lang or "ru"
        lines = [
            head("ЯЗЫК / LANGUAGE"),
            plain(f"  Текущий / current: {_LANG_NAMES.get(current, current)}"),
            dim("  Доступные языки / available:"),
        ]
        for code, name in _LANG_NAMES.items():
            mark = "  *" if code == current else "   "
            lines.append(
                mixed(
                    [
                        seg("accent", f"{mark} {name}"),
                        seg("dim", f"   /language {name}"),
                    ]
                )
            )
        lines.append(dim("  Пример: /language Русский · /language English"))
        return lines

    code = _resolve_lang(args[0])
    if code is None:
        raise CliError("Такого языка нет / No such language. Доступны: Русский · English.")

    async with ctx.open_db() as db:
        from app.models.user import User

        user = await db.get(User, ctx.user.id)
        await settings_service.set_setting(db, user, "lang", code)

    ctx.lang = code
    name = _LANG_NAMES[code]
    other = _LANG_NAMES["en" if code == "ru" else "ru"]
    return [
        ok(f"Язык интерфейса: {name} · UI language: {other}"),
        dim("/language — список языков · /settings — все настройки"),
    ]
