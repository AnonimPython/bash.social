
#* Chat commands: contact, msg, leave, send text.
#/ Команды чата: contact, msg, leave, отправка текста.

from app.cli.helpers import convert_cli, usage_hint
from app.cli.parser import strip_quotes
from app.cli.registry import command
from app.config import settings
from app.exceptions import CliError
from app.models.user import User
from app.security.sanitize import sanitize_text
from app.services import (
    block_service,
    chat_service,
    friendship_service,
    group_service,
    image_service,
    user_service,
)
from app.services.chat_service import fmt_clock
from app.utils.lines import accent, dim, err, head, mixed, ok, seg, warn
from app.utils.ratelimit import check
from app.utils.validators import validate_nick


#* The real sender: used by /msg and by plain text while a chat is open.
#/ Настоящий отправитель: используется и в /msg, и в простом тексте в открытом чате.
async def send_text(ctx, text: str) -> list:
    if ctx.user is None:
        return [err("Сначала войди в систему: /login <ник>")]
    if ctx.chat is None:
        return [
            err("Ты не в чате."),
            dim("Открой личку: /contact <ник> · Группы: /group help"),
        ]

    text = sanitize_text(strip_quotes(text).strip())
    if not text:
        return [err("Пустое сообщение.")]
    if len(text) > settings.max_msg:
        return [
            err(f"Сообщение слишком длинное. Максимум {settings.max_msg} символов.")
        ]

    if not await check(ctx.redis, f"rl:msg:{ctx.user.id}", 60, 60):
        return [err("Слишком много сообщений. Подожди минуту.")]

    async with ctx.open_db() as db:
        if ctx.chat["kind"] == "dm":
            receiver = await db.get(User, int(ctx.chat["id"]))
            if receiver is None:
                return [err("Собеседник не найден.")]
            try:
                msg = await chat_service.send_dm(db, ctx.manager, ctx.user, receiver, text)
            except CliError as exc:
                return convert_cli(exc)
            return [chat_line(ctx.user.nick, text, fmt_clock(msg.created_at))]

        gid = int(ctx.chat["id"])
        if await group_service.role_of(db, ctx.user.id, gid) is None:
            return [err("Ты не участник этой группы.")]
        msg = await chat_service.send_group_message(db, ctx.manager, ctx.user, gid, text)
        return [chat_line(ctx.user.nick, text, fmt_clock(msg.created_at))]


#* Builds a message row: nick + plain text + time. Nick and text are user
#* content, so the i18n sink must leave them untouched.
#/ Собирает строку сообщения: ник + обычный текст + время. Ник и текст — это
#/ пользовательский контент, который sink перевода не должен трогать.
def chat_line(nick: str, text: str, clock: str) -> dict:
    return mixed(
        [
            seg("accent", f"{nick}: ", raw=True),
            seg("plain", text, raw=True),
            seg("dim", "  " + clock),
        ]
    )


@command(
    "contact",
    aliases=("open",),
    usage="/contact <ник>",
    help="Открывает личный чат с пользователем и показывает историю.",
    group="СООБЩЕНИЯ",
)
async def cmd_contact(ctx, args):
    if not args:
        return usage_hint(ctx)

    nick = validate_nick(args[0])
    if ctx.user and nick == ctx.user.nick:
        raise CliError("Нельзя открыть чат с самим собой.")

    async with ctx.open_db() as db:
        target = await user_service.get_user_by_nick(db, nick)
        if target is None:
            raise CliError(
                f"Пользователь «{nick}» не найден.",
                "Проверь ник: /find <часть ника>",
            )
        if target.allow_messages == "nobody":
            raise CliError(f"«{target.nick}» запретил личные сообщения.")
        if await block_service.has_block(db, target.id, ctx.user.id):
            raise CliError(f"«{target.nick}» заблокировал(а) тебя.")
        if await block_service.has_block(db, ctx.user.id, target.id):
            raise CliError(
                f"Ты заблокировал(а) «{target.nick}».",
                f"Разблокировать: /unblock {target.nick}",
            )

        friends = await friendship_service.are_friends(db, ctx.user.id, target.id)
        if target.allow_messages == "friends" and not friends:
            raise CliError(
                f"«{target.nick}» разрешает переписку только друзьям.",
                f"Добавь его: /adduser {target.nick}",
            )

        key = chat_service.peer_key(ctx.user.id, target.id)
        history = await chat_service.fetch_dm_history(db, key)
        await chat_service.mark_dm_read(db, ctx.user.id, key)

    ctx.chat = {"kind": "dm", "id": target.id, "ref": key, "name": target.nick}

    lines = [head(f"--- {target.nick} · переписка ({len(history)}) ---")]
    for message in history:
        sender = ctx.user.nick if message.sender_id == ctx.user.id else target.nick
        lines.append(
            chat_line(sender, chat_service.message_text(message), fmt_clock(message.created_at))
        )

    lines.append(dim("Писать: /msg <текст> или просто текст · Выйти: /leave"))
    return lines


@command(
    "msg",
    usage="/msg <текст>",
    help="Отправляет сообщение в текущий чат. Можно просто писать текст без /msg.",
    group="СООБЩЕНИЯ",
)
async def cmd_msg(ctx, args):
    return await send_text(ctx, " ".join(args))


#* Downloads an image by URL, compresses it and sends it to the current chat.
#/ Скачивает картинку по ссылке, сжимает и отправляет в текущий чат.
@command(
    "img",
    usage="/img <ссылка>",
    help="Отправляет картинку по ссылке в текущий чат (jpeg/jpg/png/webp).",
    group="СООБЩЕНИЯ",
)
async def cmd_img(ctx, args):
    if ctx.user is None:
        return [err("Сначала войди в систему: /login <ник>")]
    if ctx.chat is None:
        return [
            err("Ты не в чате."),
            dim("Открой личку: /contact <ник> · Группы: /group help"),
        ]
    if not args:
        return usage_hint(ctx)

    url = strip_quotes(" ".join(args)).strip()
    if not await check(ctx.redis, f"rl:msg:{ctx.user.id}", 60, 60):
        return [err("Слишком много сообщений. Подожди минуту.")]

    try:
        path = await image_service.fetch_and_cache(url)
    except CliError as exc:
        return convert_cli(exc)

    text = image_service.IMG_PREFIX + path

    async with ctx.open_db() as db:
        if ctx.chat["kind"] == "dm":
            receiver = await db.get(User, int(ctx.chat["id"]))
            if receiver is None:
                return [err("Собеседник не найден.")]
            try:
                msg = await chat_service.send_dm(db, ctx.manager, ctx.user, receiver, text)
            except CliError as exc:
                return convert_cli(exc)
            return [chat_line(ctx.user.nick, text, fmt_clock(msg.created_at))]

        gid = int(ctx.chat["id"])
        if await group_service.role_of(db, ctx.user.id, gid) is None:
            return [err("Ты не участник этой группы.")]
        msg = await chat_service.send_group_message(db, ctx.manager, ctx.user, gid, text)
        return [chat_line(ctx.user.nick, text, fmt_clock(msg.created_at))]


@command(
    "leave",
    usage="/leave",
    help="Выходит из текущего чата — личного или группового.",
    group="СООБЩЕНИЯ",
)
async def cmd_leave(ctx, args):
    if ctx.chat is None:
        return [warn("Ты не находишься в чате.")]

    name = ctx.chat.get("name", "?")
    kind = ctx.chat.get("kind")
    chat_id = ctx.chat.get("id")
    ctx.chat = None

    #* Notify peers that this user left the conversation.
    #/ Уведомляем собеседников, что пользователь вышел из переписки.
    if kind == "dm" and chat_id:
        await ctx.manager.send_to_user(
            int(chat_id),
            {"type": "notice", "kind": "leave", "from": ctx.user.nick},
        )
    elif kind == "group" and chat_id:
        async with ctx.open_db() as db:
            members = await chat_service.group_member_ids(db, int(chat_id))
        await ctx.manager.send_to_members(
            members,
            ctx.user.id,
            {"type": "notice", "kind": "leave", "from": ctx.user.nick, "group": name},
        )

    return [ok(f"Ты вышел из чата «{name}».")]


#* Wipes the whole history of the current chat. The chat stays open and usable.
#/ Стирает всю историю текущего чата. Сам чат остаётся открытым и рабочим.
@command(
    "clear_chat",
    aliases=("wipe",),
    usage="/clear_chat",
    help="Удаляет все сообщения текущего чата. Сам чат остаётся открытым.",
    group="СООБЩЕНИЯ",
)
async def cmd_clear_chat(ctx, args):
    if ctx.chat is None:
        return [warn("Ты не находишься в чате.")]

    kind = ctx.chat.get("kind")
    chat_id = ctx.chat.get("id")

    async with ctx.open_db() as db:
        if kind == "dm":
            count = await chat_service.clear_dm(db, ctx.chat.get("ref"))
        elif kind == "group":
            gid = int(chat_id)
            if await group_service.role_of(db, ctx.user.id, gid) is None:
                return [err("Ты не участник этой группы.")]
            count = await chat_service.clear_group(db, gid)
        else:
            return [err("Непонятный тип чата.")]

    return [
        ok(f"История чата очищена: удалено сообщений — {count}."),
        dim("Чат пуст, но можно продолжать переписываться — просто вводи текст."),
    ]
