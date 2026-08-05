
#* Friends commands: add, accept, reject, lists, search.
#/ Команды друзей: добавить, принять, отклонить, списки, поиск.

from app.cli.helpers import usage_hint
from app.cli.parser import parse_page
from app.cli.registry import command
from app.exceptions import CliError
from app.i18n import t
from app.models.user import User
from app.services import chat_service, friendship_service, group_service, user_service
from app.utils.lines import accent, dim, err, head, mixed, ok, seg


#* Ids of users currently online, from the Redis presence set.
#/ Id пользователей, которые сейчас онлайн, из presence-множества Redis.
async def online_ids(ctx) -> set[int]:
    raw = await ctx.redis.smembers("presence:online")
    return {int(x) for x in raw}


@command(
    "adduser",
    usage="/adduser <ник>",
    help="Отправляет заявку в друзья. Друзьями станете после её принятия.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_adduser(ctx, args):
    if not args:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        target = await friendship_service.send_request(db, ctx.user, args[0])

    #* Live notice for the person who got a friend request, with how to accept.
    #/ Живое уведомление тому, кому отправили заявку, с подсказкой как принять.
    await ctx.manager.send_to_user(
        target.id,
        {"type": "notice", "kind": "friend_request", "from": ctx.user.nick},
    )

    return [
        ok(f"Заявка в друзья отправлена «{target.nick}»."),
        dim(f"Как только он(а) примет заявку, вы станете друзьями."),
        dim("Статус заявок: /requests"),
    ]


@command(
    "accept",
    usage="/accept <ник>",
    help="Принимает заявку в друзья: /accept <ник>.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_accept(ctx, args):
    if not args:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        requester = await friendship_service.accept_request(db, ctx.user, args[0])

    #* Live notice for the requester: friendship confirmed + how to chat.
    #/ Живое уведомление отправителю: дружба подтверждена + как начать чат.
    await ctx.manager.send_to_user(
        requester.id,
        {"type": "notice", "kind": "friend_accept", "from": ctx.user.nick},
    )

    return [
        ok(f"Заявка принята. «{requester.nick}» теперь твой друг."),
        dim(f"Начать чат: /contact {requester.nick}"),
    ]


@command(
    "reject",
    aliases=("deny",),
    usage="/reject <ник>",
    help="Отклоняет входящую заявку в друзья: /reject <ник>.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_reject(ctx, args):
    if not args:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        requester = await friendship_service.reject_request(db, ctx.user, args[0])

    await ctx.manager.send_to_user(
        requester.id,
        {"type": "notice", "kind": "friend_reject", "from": ctx.user.nick},
    )

    return [ok(f"Заявка от «{requester.nick}» отклонена.")]


@command(
    "requests",
    aliases=("req",),
    usage="/requests",
    help="Показывает входящие и исходящие заявки в друзья.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_requests(ctx, args):
    async with ctx.open_db() as db:
        incoming = await friendship_service.incoming_requests(db, ctx.user.id)
        outgoing = await friendship_service.outgoing_requests(db, ctx.user.id)

    lines = [head("ЗАЯВКИ В ДРУЗЬЯ")]

    if incoming:
        lines.append(dim("  Входящие — принять или отклонить:"))
        for u in incoming:
            lines.append(
                mixed(
                    [
                        seg("accent", f"  {u.nick}"),
                        seg("dim", f"  /accept {u.nick} · /reject {u.nick}"),
                    ]
                )
            )
    else:
        lines.append(dim("  Входящих заявок нет."))

    if outgoing:
        lines.append(dim("  Ожидают ответа:"))
        for u in outgoing:
            lines.append(mixed([seg("plain", f"  {u.nick}"), seg("dim", "  ещё не ответил(а)")]))
    else:
        lines.append(dim("  Исходящих заявок нет."))

    lines.append(dim("  Добавить в друзья: /adduser <ник>"))
    return lines


@command(
    "deluser",
    usage="/deluser <ник>",
    help="Удаляет пользователя из списка друзей.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_deluser(ctx, args):
    if not args:
        return usage_hint(ctx)

    async with ctx.open_db() as db:
        target = await friendship_service.remove_friend(db, ctx.user, args[0])

    return [ok(f"«{target.nick}» удалён из списка друзей.")]


@command(
    "find",
    usage="/find <часть ника> [страница]",
    help="Ищет пользователей по части ника без точного совпадения.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_find(ctx, args):
    if not args:
        return usage_hint(ctx)

    term = args[0].strip().lower()
    if len(term) < 2:
        return [err("Введи минимум 2 символа для поиска.")]

    page = parse_page(args[1]) if len(args) > 1 else 1

    async with ctx.open_db() as db:
        users, total = await user_service.search_users(db, term, page)
        friend_ids = await friendship_service.friend_ids_of(db, ctx.user.id)

    online = await online_ids(ctx)
    pages = user_service.pages_for(total)

    lines = [head(f"ПОИСК «{term}» · найдено {total}")]
    if not users:
        lines.append(dim("  Никого не нашли. Попробуй другой фрагмент."))

    for i, u in enumerate(users, 1):
        tags = []
        if u.id in online:
            tags.append("online")
        if u.id in friend_ids:
            tags.append(t("друг"))
        row = [seg("accent", f"  {i:>3}"), seg("plain", f"  {u.nick}")]
        if tags:
            row.append(seg("dim", f"  ({', '.join(tags)})"))
        lines.append(mixed(*row))

    lines.append(dim(f"  Страница {page} из {pages} · далее: /find {term} {page + 1}"))
    return lines


@command(
    "ls",
    aliases=("list",),
    usage="/ls <раздел> [страница]",
    help="Универсальный список: /ls user · my_users · groups · unread.",
    group="ПОИСК И ДРУЗЬЯ",
)
async def cmd_ls(ctx, args):
    section = args[0] if args else ""
    if not section:
        return [err("Укажи раздел."), dim("Разделы: user · my_users · groups · unread")]

    page = parse_page(args[1]) if len(args) > 1 else 1

    if section == "user":
        return await ls_users(ctx, page)
    if section in ("my_users", "my_friends"):
        return await ls_friends(ctx, page)
    if section == "groups":
        return await ls_groups(ctx)
    if section == "unread":
        return await ls_unread(ctx)

    return [err(f"Неизвестный раздел «{section}»."), dim("Разделы: user · my_users · groups · unread")]


async def ls_users(ctx, page: int) -> list:
    async with ctx.open_db() as db:
        users, total = await user_service.list_users(db, page)
        friend_ids = await friendship_service.friend_ids_of(db, ctx.user.id)

    online = await online_ids(ctx)
    pages = user_service.pages_for(total)

    lines = [head(f"ПОЛЬЗОВАТЕЛИ · всего {total}")]
    if not users:
        lines.append(dim("  Пусто."))

    for i, u in enumerate(users, 1):
        tags = []
        if u.id in online:
            tags.append("online")
        if u.id in friend_ids:
            tags.append(t("друг"))
        row = [seg("accent", f"  {i:>3}"), seg("plain", f"  {u.nick}")]
        if tags:
            row.append(seg("dim", f"  ({', '.join(tags)})"))
        lines.append(mixed(*row))

    lines.append(dim(f"  Страница {page} из {pages} · далее: /ls user {page + 1}"))
    return lines


#* Friend list with an explicit online/offline column and unread counts.
#/ Список друзей с явным столбцом онлайн/офлайн и счётчиками непрочитанного.
async def ls_friends(ctx, page: int) -> list:
    async with ctx.open_db() as db:
        friends, total = await friendship_service.list_friends(db, ctx.user.id, page)
        unread = await chat_service.unread_per_sender(db, ctx.user.id)

    online = await online_ids(ctx)
    pages = user_service.pages_for(total)

    lines = [head(f"МОИ ДРУЗЬЯ · всего {total}")]
    if not friends:
        lines.append(dim("  Пусто. Добавь друзей: /adduser <ник>"))

    for i, f in enumerate(friends, 1):
        is_online = f.id in online
        n = unread.get(f.id, 0)
        row = [
            seg("accent", f"  {i:>3}"),
            seg("plain", f"  {f.nick}"),
            seg(
                "ok" if is_online else "dim",
                f"  {t('онлайн') if is_online else t('офлайн')}",
            ),
        ]
        if n:
            row.append(seg("dim", f"  ({n} нов.)"))
        lines.append(mixed(*row))

    lines.append(dim(f"  Страница {page} из {pages} · открыть: /contact <ник>"))
    return lines


async def ls_groups(ctx) -> list:
    async with ctx.open_db() as db:
        rows = await group_service.my_groups(db, ctx.user.id)
        items = []
        for group, role in rows:
            members = await group_service.group_member_count(db, group.id)
            unread = await group_service.unread_group(db, ctx.user.id, group.id)
            items.append((group, role, members, unread))

    lines = [head(f"МОИ ГРУППЫ · всего {len(items)}")]
    if not items:
        lines.append(dim("  Пусто. Создай: /mk_group <название>"))

    for i, (group, role, members, unread) in enumerate(items, 1):
        tags = [f"роль: {role}", f"членов: {members}"]
        if unread:
            tags.append(f"{unread} нов.")
        row = [
            seg("accent", f"  {i:>3}"),
            seg("plain", f"  {group.name}"),
            seg("dim", f"  ({', '.join(tags)})"),
            seg("dim", f"  [{group.slug}]"),
        ]
        lines.append(mixed(*row))

    lines.append(dim("  Войти: /group <код> · участники: /group members"))
    return lines


async def ls_unread(ctx) -> list:
    lines = [head("НЕПРОЧИТАННОЕ")]
    found = False

    async with ctx.open_db() as db:
        dm = await chat_service.unread_per_sender(db, ctx.user.id)
        for sender_id, count in dm.items():
            user = await db.get(User, sender_id)
            if user:
                lines.append(mixed([seg("accent", f"  {user.nick}"), seg("plain", f" — {count} новых")]))
                found = True

        rows = await group_service.my_groups(db, ctx.user.id)
        for group, _ in rows:
            count = await group_service.unread_group(db, ctx.user.id, group.id)
            if count:
                lines.append(mixed([seg("accent", f"  {group.name}"), seg("plain", f" — {count} новых")]))
                found = True

    if not found:
        lines.append(dim("  Непрочитанных сообщений нет."))

    lines.append(dim("  Открыть: /contact <ник> · /group <код>"))
    return lines
