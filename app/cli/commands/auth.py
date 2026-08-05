
#* Auth commands: register, login, password, logout, whoami.
#/ Команды входа: register, login, password, logout, whoami.

import random

from app.cli.helpers import usage_hint
from app.cli.registry import command
from app.exceptions import CliError
from app.services import auth_service, friendship_service, session_service
from app.services.chat_service import fmt_date, unread_dm_total
from app.services.group_service import my_groups, unread_group
from app.services.user_service import get_user_by_nick
from app.utils.lines import accent, dim, head, mixed, ok, plain, seg, warn
from app.utils.validators import validate_nick

#* Random one-line greetings shown after register/login.
#/ Случайные приветствия в одну строку после входа или регистрации.
_RU_GREETINGS = (
    "Терминал готов к работе. Удачной переписки!",
    "Соединение установлено. Рад видеть тебя снова.",
    "Канал открыт. Добро пожаловать в сеть.",
    "Ты снова в игре. Пусть сообщения летят быстро.",
    "Кто-то сказал «мессенджер» — и вот ты здесь.",
)

_EN_GREETINGS = (
    "Terminal is ready. Happy chatting!",
    "Connection established. Good to see you again.",
    "Channel open. Welcome to the network.",
    "You're back in the game. May your messages fly fast.",
    "Somebody said 'messenger' — and here you are.",
)


def _greeting(lang: str) -> dict:
    pool = _RU_GREETINGS if (lang or "ru") == "ru" else _EN_GREETINGS
    return dim(random.choice(pool))


@command(
    "register",
    usage="/register <ник> <пароль>",
    help="Создаёт аккаунт и сразу входит в систему.",
    group="АККАУНТ",
    auth=False,
    public=True,
)
async def cmd_register(ctx, args):
    if ctx.chat:
        raise CliError("Сначала выйди из чата: /leave")
    if ctx.user is not None:
        raise CliError(f"Ты уже вошёл как {ctx.user.nick}. Используй /logout")
    if len(args) < 2:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        user, token = await auth_service.register_user(db, ctx.redis, args[0], args[1], ctx.ip)

    ctx.user = user
    ctx.token = token
    ctx.session_payload = {"token": token, "nick": user.nick}

    return [
        head("bash.social — РЕГИСТРАЦИЯ"),
        ok(f"Добро пожаловать, {user.nick}!"),
        _greeting(user.lang),
        plain("Аккаунт создан. Ты автоматически вошёл в систему."),
        dim("Совет: набери /help, чтобы увидеть список команд."),
    ]


@command(
    "login",
    usage="/login <ник>",
    help="Начинает вход. Дальше система запросит пароль (/password).",
    group="АККАУНТ",
    auth=False,
    public=True,
)
async def cmd_login(ctx, args):
    if ctx.chat:
        raise CliError("Сначала выйди из чата: /leave")
    if ctx.user is not None:
        raise CliError(f"Ты уже вошёл как {ctx.user.nick}. Используй /logout")
    if not args:
        return usage_hint(ctx)

    nick = await auth_service.start_login(ctx.redis, ctx.ip, args[0])
    return [
        ok("Вход запущен."),
        plain(f"Пользователь: {nick}"),
        dim("Введи пароль: /password <пароль>"),
    ]


@command(
    "password",
    usage="/password <пароль>",
    help="Вводит пароль после /login. Пароль не показывается в истории команд.",
    group="АККАУНТ",
    auth=False,
    public=True,
)
async def cmd_password(ctx, args):
    if ctx.user is not None:
        raise CliError("Ты уже вошёл в систему.")
    if ctx.chat:
        raise CliError("Сначала выйди из чата: /leave")
    if not args:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        user, token = await auth_service.finish_login(db, ctx.redis, ctx.ip, args[0])

    ctx.user = user
    ctx.token = token
    ctx.session_payload = {"token": token, "nick": user.nick}

    return [
        ok(f"Вход выполнен. Добро пожаловать, {user.nick}!"),
        _greeting(user.lang),
        dim("Совет: набери /help, чтобы увидеть список команд."),
    ]


@command(
    "logout",
    usage="/logout",
    help="Завершает сессию. Внутри чата недоступно — сначала /leave.",
    group="АККАУНТ",
)
async def cmd_logout(ctx, args):
    if ctx.chat:
        raise CliError("Нельзя выйти из аккаунта прямо в чате. Сначала /leave")

    uid = ctx.user.id
    nick = ctx.user.nick
    await session_service.destroy_session(ctx.redis, ctx.token)

    ctx.user = None
    ctx.token = None
    ctx.chat = None
    ctx.logout = True
    await ctx.redis.delete(f"chat:user:{uid}")

    return [ok(f"Сессия завершена. До встречи, {nick}!")]


@command(
    "whoami",
    usage="/whoami",
    help="Показывает информацию о твоём аккаунте.",
    group="АККАУНТ",
)
async def cmd_whoami(ctx, args):
    me = ctx.user
    online = ctx.manager.is_online(me.id)
    chat_name = ctx.chat.get("name") if ctx.chat else "нет"

    async with ctx.open_db() as db:
        friends = await friendship_service.friends_count(db, me.id)
        dm_unread = await unread_dm_total(db, me.id)
        groups = await my_groups(db, me.id)
        g_unread = 0
        for group, _ in groups:
            g_unread += await unread_group(db, me.id, group.id)

    invites = "on" if me.allow_invites else "off"
    return [
        head("ПРОФИЛЬ"),
        mixed([seg("dim", "  ник: "), seg("accent", me.nick)]),
        mixed([seg("dim", "  статус: "), seg("plain", "online" if online else "offline")]),
        mixed([seg("dim", "  тема: "), seg("plain", me.theme)]),
        mixed([seg("dim", "  друзей: "), seg("plain", str(friends))]),
        mixed([seg("dim", "  непрочитанных: "), seg("plain", str(dm_unread + g_unread))]),
        mixed([seg("dim", "  активный чат: "), seg("plain", chat_name)]),
        mixed([seg("dim", "  политика сообщений: "), seg("plain", me.allow_messages)]),
        mixed([seg("dim", "  приглашения в группы: "), seg("plain", invites)]),
        dim("  Настройки: /settings · Тема: /theme"),
    ]


@command(
    "whois",
    aliases=("whoisuser",),
    usage="/whois <ник>",
    help="Публичная информация о другом пользователе.",
    group="АККАУНТ",
)
async def cmd_whois(ctx, args):
    if not args:
        return usage_hint(ctx)

    nick = validate_nick(args[0])

    async with ctx.open_db() as db:
        target = await get_user_by_nick(db, nick)
        if target is None:
            raise CliError(
                f"Пользователь «{nick}» не найден.",
                "Проверь ник: /find <часть ника>",
            )
        friends = await friendship_service.friends_count(db, target.id)
        is_friend = await friendship_service.are_friends(db, ctx.user.id, target.id)

    online = ctx.manager.is_online(target.id)
    lines = [
        head(f"ПОЛЬЗОВАТЕЛЬ {target.nick}"),
        mixed([seg("dim", "  статус: "), seg("plain", "online" if online else "offline")]),
        mixed([seg("dim", "  друзей: "), seg("plain", str(friends))]),
        mixed([seg("dim", "  в сети с: "), seg("plain", fmt_date(target.created_at))]),
    ]
    if is_friend:
        lines.append(ok("  друг"))

    lines.append(dim(f"  Написать: /contact {target.nick} · Добавить: /adduser {target.nick}"))
    return lines
