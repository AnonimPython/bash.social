
#* Routes every input line to a command handler.
#/ Маршрутизация каждой введённой строки к обработчику команд.

from app.cli import commands  # noqa: F401  (регистрация всех команд)
from app.cli.context import TermContext, build_prompt, load_chat, save_chat
from app.cli.parser import split_args, split_command, strip_quotes
from app.cli.registry import COMMANDS
from app.config import settings
from app.exceptions import CliError
from app.i18n import default_lang, reset_lang, set_lang, translate
from app.services.session_service import session_user
from app.utils.lines import dim, err
from app.utils.ratelimit import check

#* Primary entrypoint. Every typed line lands here, gets routed and returns a payload.
#? Главная точка входа. Каждая набранная строка приходит сюда и превращается в ответ.
async def dispatch(ctx: TermContext, raw: str) -> dict:
    raw = (raw or "").strip()
    if not raw:
        return out(ctx, [dim("...")])

    name, rest = split_command(raw)
    args = split_args(rest) if name else []

    ctx.user = await _load_user(ctx)

    #* Handlers translate via app.i18n.t() with the language of this user.
    #/ Обработчики переводят через app.i18n.t() языком этого пользователя.
    token = set_lang(ctx.lang or (ctx.user.lang if ctx.user else None))
    try:
        if ctx.user is None:
            ctx.chat = None
        else:
            ctx.chat = await load_chat(ctx.redis, ctx.user.id)
            if _historable(name):
                await ctx.redis.lpush(f"hist:{ctx.user.id}", raw)
                await ctx.redis.ltrim(f"hist:{ctx.user.id}", 0, settings.hist_len - 1)
            if not await check(ctx.redis, f"rl:cmd:{ctx.user.id}", 180, 60):
                return out(ctx, [err("Слишком много команд. Подожди секунду.")])

        #* Plain text: treat as a message in the active chat.
        #/ Обычный текст: считаем сообщением в активном чате.
        if name is None:
            from app.cli.commands.chat import send_text

            return out(ctx, await send_text(ctx, rest))

        #* Confirmation choices answer a pending action (e.g. /delete_account).
        #/ Выбор подтверждения отвечает на ожидающее действие (например /delete_account).
        if name in ("y", "n"):
            return out(ctx, await _handle_confirm(ctx, accept=name == "y"))

        cmd = COMMANDS.get(name)
        if cmd is None:
            return out(
                ctx,
                [
                    err(f"Команда /{name} не найдена."),
                    dim("Набери /help — полный список команд."),
                ],
            )

        ctx.cmd = cmd

        #* /команда help — универсальная подсказка. Команды с self_help сами её выводят.
        #/ /команда help — универсальная подсказка. Команды с self_help выводят её сами.
        if args and args[0] == "help" and not cmd.self_help:
            return out(ctx, [_help_of(cmd)])

        if cmd.auth and not ctx.user:
            return out(ctx, [err("Сначала войди в систему: /login <ник>")])

        try:
            lines = await cmd.handler(ctx, args)
        except CliError as exc:
            lines = _convert_error(exc)
        finally:
            if ctx.user is not None:
                await save_chat(ctx.redis, ctx.user.id, ctx.chat)

        return out(ctx, lines)
    finally:
        reset_lang(token)


#* Privacy: only non-secret command lines may be saved to the server history.
#* Plain chat text, /msg bodies and /password (which carries the login secret)
#* must never appear in the account history.
#? Приватность: в серверную историю попадают только несекретные команды.
#? Текст чата, содержимое /msg и /password (содержит пароль) не сохраняются.
_PRIVATE_COMMANDS = {"password", "msg", "contact"}


def _historable(name: str | None) -> bool:
    if name is None:
        return False
    return name.lower() not in _PRIVATE_COMMANDS


#* Rebuilds user + theme + language from the bearer token at command start.
#/ В начале каждой команды восстанавливаем пользователя, тему и язык по токену.
async def _load_user(ctx: TermContext):
    if not ctx.token:
        return None

    async with ctx.open_db() as db:
        user = await session_user(db, ctx.redis, ctx.token)
        if user is not None:
            ctx.theme = user.theme
            ctx.lang = user.lang
        return user


#* Handles /y and /n against the pending confirmation of a user.
#/ Обрабатывает /y и /n относительно ожидающего подтверждения пользователя.
async def _handle_confirm(ctx: TermContext, accept: bool) -> list:
    from app.cli import confirm
    from app.services import account_service
    from app.utils.lines import ok

    if ctx.user is None:
        return [err("Сначала войди в систему: /login <ник>")]

    pending = await confirm.resolve(ctx.redis, ctx.user.id)
    if pending is None:
        return [err("Нет действия для подтверждения."), dim("Например: /delete_account")]

    if pending.get("action") == "delete_account":
        if not accept:
            return [ok("Удаление отменено.")]
        async with ctx.open_db() as db:
            await account_service.delete_account(db, ctx.redis, ctx.user)
        ctx.user = None
        ctx.token = None
        ctx.chat = None
        ctx.lang = None
        ctx.logout = True
        return [
            ok("Аккаунт удалён навсегда. До свидания!"),
            dim("Если захочешь вернуться — создай новый: /register <ник> <пароль>"),
        ]

    if pending.get("action") == "block":
        if not accept:
            return [ok("Блокировка отменена.")]
        from app.models.user import User
        from app.services import block_service

        async with ctx.open_db() as db:
            target = await db.get(User, int(pending["target_id"]))
            if target is None:
                return [err("Пользователь не найден.")]
            await block_service.block_user(db, ctx.user, target)
        return [
            ok(f"«{target.nick}» заблокирован(а)."),
            dim(
                f"Он(а) не сможет писать тебе. Разблокировать: /unblock {target.nick}"
            ),
        ]

    return [err(f"Неизвестное действие «{pending.get('action')}».")]


def _help_of(cmd):
    from app.utils.lines import accent, plain

    return [accent(cmd.usage), plain(cmd.help)]


def _convert_error(exc: CliError) -> list:
    from app.utils.lines import err as err_line

    converted = []
    for item in exc.items:
        converted.append(item if isinstance(item, dict) else err_line(str(item)))
    return converted


#* Wraps handler output into a full client payload: prompt, chat, theme, session.
#? Оборачивает вывод обработчика в полный ответ клиенту: промпт, чат, тема, сессия.
def out(ctx: TermContext, lines: list) -> dict:
    lang = ctx.lang or (ctx.user.lang if ctx.user else None) or default_lang()
    payload: dict = {"lines": _translate_lines(lines, lang)}

    if ctx.user is not None:
        payload["prompt"] = build_prompt(ctx.user.nick, ctx.chat)
        payload["chat"] = ctx.chat
        payload["theme"] = ctx.theme or ctx.user.theme
        payload["lang"] = lang
        payload["notifications"] = bool(ctx.user.notifications)
        payload["me"] = {"nick": ctx.user.nick, "theme": payload["theme"]}
    else:
        payload["prompt"] = build_prompt(None, None)
        payload["chat"] = None
        payload["lang"] = lang
        payload["me"] = None

    if ctx.session_payload:
        payload["session"] = ctx.session_payload
        ctx.session_payload = None

    if ctx.logout:
        payload["logout"] = True

    return payload


#* Sink: every string that reaches the client is translated here. User content
#* (messages, nicks, past commands) is marked with i18n=False and left alone.
#/ Sink: каждая строка, дошедшая до клиента, переводится здесь. Пользовательский
#/ контент (сообщения, ники, история команд) помечен i18n=False и не трогается.
def _translate_lines(lines: list, lang: str) -> list:
    for line in lines:
        if not isinstance(line, dict) or line.get("i18n") is False:
            continue
        if line.get("seg") and isinstance(line["seg"], list):
            for span in line["seg"]:
                if isinstance(span, dict) and span.get("i18n") is not False:
                    span["text"] = translate(span["text"], lang)
        elif line.get("text"):
            line["text"] = translate(line["text"], lang)
    return lines
