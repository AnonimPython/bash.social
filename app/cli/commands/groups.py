
#* Group commands: create, join, invite, kick, members.
#/ Команды групп: создать, вступить, пригласить, кикнуть, участники.

import re

from sqlalchemy import select

from app.cli.helpers import usage_hint
from app.cli.registry import command
from app.config import settings
from app.exceptions import CliError
from app.models.user import User
from app.services import chat_service, group_service
from app.services.chat_service import fmt_clock
from app.utils.lines import accent, dim, err, head, mixed, ok, plain, seg, warn

#* Group slug is a 6-char base36 code, same one used to join.
#/ Код группы — 6 символов base36, тот же, что и для входа.
SLUG_RE = re.compile(r"^[0-9a-z]{6}$")

GROUP_SUBS = ("help", "create", "join", "invite", "leave", "kick", "rename", "members", "delete")


@command(
    "group",
    usage="/group <подкоманда>",
    help="Управление группами: create · join · invite · leave · kick · rename · members.",
    group="ГРУППЫ",
    self_help=True,
)
async def cmd_group(ctx, args):
    sub = args[0] if args else "help"

    if sub == "help":
        return group_help_lines()
    if sub == "create":
        return await group_create(ctx, " ".join(args[1:]).strip())
    if sub == "join":
        if len(args) < 2:
            return usage_hint(ctx)
        return await group_enter(ctx, args[1], join=True)
    if sub == "invite":
        if len(args) < 2:
            return usage_hint(ctx)
        return await group_invite(ctx, args[1])
    if sub == "leave":
        return await group_leave(ctx)
    if sub == "kick":
        if len(args) < 2:
            return usage_hint(ctx)
        return await group_kick(ctx, args[1])
    if sub == "rename":
        if len(args) < 2:
            return usage_hint(ctx)
        return await group_rename(ctx, " ".join(args[1:]).strip())
    if sub == "members":
        return await group_members_list(ctx)
    if sub == "delete":
        return await group_delete(ctx)

    if SLUG_RE.fullmatch(sub):
        return await group_enter(ctx, sub)

    return [
        err(f"Неизвестная подкоманда /group {sub}"),
        dim("Список подкоманд: /group help"),
    ]


@command(
    "mk_group",
    usage="/mk_group <название>",
    help="Создаёт группу и сразу открывает её чат.",
    group="ГРУППЫ",
)
async def cmd_mk_group(ctx, args):
    return await group_create(ctx, " ".join(args).strip())


def group_help_lines() -> list:
    return [
        head("КОМАНДЫ /group"),
        plain("  /group create <название>   — создать группу"),
        plain("  /group join <код>          — вступить по коду-приглашению"),
        plain("  /group invite <ник>        — пригласить друга (только создатель)"),
        plain("  /group members             — участники текущей группы"),
        plain("  /group kick <ник>          — исключить (создатель/админ)"),
        plain("  /group rename <название>   — переименовать (только создатель)"),
        plain("  /group leave               — выйти из текущей группы"),
        plain("  /group delete              — удалить группу с перепиской (создатель)"),
        plain("  /group <код>               — открыть группу"),
        dim("  Создать коротко: /mk_group <название>"),
    ]


async def group_create(ctx, name: str) -> list:
    name = name.strip()
    if not name:
        return usage_hint(ctx)
    if len(name) > settings.group_name_max:
        raise CliError(
            f"Название группы слишком длинное. Максимум {settings.group_name_max} символов."
        )

    async with ctx.open_db() as db:
        group = await group_service.create_group(db, ctx.user, name)

    ctx.chat = {"kind": "group", "id": group.id, "ref": f"g:{group.id}", "name": group.name}

    return [
        head("ГРУППА СОЗДАНА"),
        ok(f"«{group.name}» создана."),
        accent(f"  Код группы: {group.slug}"),
        plain("Ты внутри группы — пиши сообщения сразу."),
        dim("Вступить по коду: /group join <код> · Пригласить: /group invite <ник> · Выйти: /leave"),
    ]


async def group_enter(ctx, slug: str, join: bool = False) -> list:
    async with ctx.open_db() as db:
        group = await group_service.group_by_slug(db, slug)
        if group is None:
            raise CliError(f"Группа с кодом «{slug}» не найдена.")

        if join:
            await group_service.join_group(db, ctx.user, slug)

        role = await group_service.role_of(db, ctx.user.id, group.id)
        if role is None:
            raise CliError("Ты не участник этой группы.", f"Вступить: /group join {slug}")

        history = await chat_service.fetch_group_history(db, group.id)
        await group_service.mark_group_read(db, ctx.user.id, group.id)
        members = await group_service.group_members(db, group.id)
        member_count = await group_service.group_member_count(db, group.id)

        sender_ids = {message.sender_id for message in history}
        nicks = {ctx.user.id: ctx.user.nick}
        if sender_ids:
            user_rows = await db.execute(
                select(User.id, User.nick).where(User.id.in_(sender_ids))
            )
            for uid, nick in user_rows:
                nicks[uid] = nick

        lines = [
            head(
                f"--- {group.name} · группа [{group.slug}] · участников {member_count} · "
                f"в чате {len(history)} сообщений ---"
            )
        ]
        for message in history:
            sender = nicks.get(message.sender_id, "?")
            lines.append(
                mixed(
                    [
                        seg("accent", f"{sender}: ", raw=True),
                        seg("plain", chat_service.message_text(message), raw=True),
                        seg("dim", "  " + fmt_clock(message.created_at)),
                    ]
                )
            )

    ctx.chat = {"kind": "group", "id": group.id, "ref": f"g:{group.id}", "name": group.name}
    lines.append(dim("Писать: /msg <текст> или просто текст · Выйти: /leave"))
    return lines


async def group_invite(ctx, nick: str) -> list:
    if not ctx.chat or ctx.chat.get("kind") != "group":
        return [err("Сначала войди в группу: /group <код>")]

    gid = int(ctx.chat["id"])
    async with ctx.open_db() as db:
        group = await group_service.group_by_id(db, gid)
        if group is None:
            raise CliError("Группа не найдена.")
        if await group_service.role_of(db, ctx.user.id, gid) is None:
            raise CliError("Ты не участник этой группы.")
        target = await group_service.invite_group(db, ctx.user, group, nick)

    return [ok(f"«{target.nick}» приглашён в группу «{group.name}».")]


async def group_leave(ctx) -> list:
    if not ctx.chat or ctx.chat.get("kind") != "group":
        return [warn("Ты не в группе.")]

    gid = int(ctx.chat["id"])
    name = ctx.chat["name"]
    async with ctx.open_db() as db:
        group = await group_service.group_by_id(db, gid)
        if group is not None:
            await group_service.leave_group(db, ctx.user, group)

    ctx.chat = None
    return [ok(f"Ты вышел из группы «{name}».")]


async def group_delete(ctx) -> list:
    if not ctx.chat or ctx.chat.get("kind") != "group":
        return [err("Сначала войди в группу: /group <код>")]

    gid = int(ctx.chat["id"])
    name = ctx.chat["name"]
    async with ctx.open_db() as db:
        group = await group_service.group_by_id(db, gid)
        if group is None:
            raise CliError("Группа не найдена.")
        members = await chat_service.group_member_ids(db, gid)
        await group_service.delete_group(db, ctx.user, group)

    #* Everyone in the room learns it's gone.
    #/ Все участники узнают, что комната удалена.
    await ctx.manager.send_to_members(
        members,
        ctx.user.id,
        {"type": "notice", "kind": "group_delete", "group": name},
    )
    ctx.chat = None
    return [ok(f"Группа «{name}» удалена вместе со всей перепиской.")]


async def group_kick(ctx, nick: str) -> list:
    if not ctx.chat or ctx.chat.get("kind") != "group":
        return [err("Сначала войди в группу: /group <код>")]

    gid = int(ctx.chat["id"])
    async with ctx.open_db() as db:
        group = await group_service.group_by_id(db, gid)
        if group is None:
            raise CliError("Группа не найдена.")
        target = await group_service.kick_group(db, ctx.user, group, nick)

    return [ok(f"«{target.nick}» исключён из группы «{group.name}».")]


async def group_rename(ctx, name: str) -> list:
    if not ctx.chat or ctx.chat.get("kind") != "group":
        return [err("Сначала войди в группу: /group <код>")]
    if not name:
        return usage_hint(ctx)
    if len(name) > settings.group_name_max:
        raise CliError(
            f"Название группы слишком длинное. Максимум {settings.group_name_max} символов."
        )

    gid = int(ctx.chat["id"])
    async with ctx.open_db() as db:
        group = await group_service.group_by_id(db, gid)
        if group is None:
            raise CliError("Группа не найдена.")
        await group_service.rename_group(db, ctx.user, group, name)

    ctx.chat["name"] = name
    return [ok(f"Группа переименована: «{name}».")]


async def group_members_list(ctx) -> list:
    if not ctx.chat or ctx.chat.get("kind") != "group":
        return [err("Сначала войди в группу: /group <код>")]

    gid = int(ctx.chat["id"])
    async with ctx.open_db() as db:
        group = await group_service.group_by_id(db, gid)
        if group is None:
            raise CliError("Группа не найдена.")
        members = await group_service.group_members(db, gid)

    lines = [head(f"УЧАСТНИКИ ГРУППЫ «{group.name}»")]
    for i, (nick, role) in enumerate(members, 1):
        marker = " *" if role == "owner" else ""
        lines.append(
            mixed(
                [
                    seg("accent", f"  {i:>3}"),
                    seg("plain", f"  {nick}"),
                    seg("dim", f"  ({role}{marker})"),
                ]
            )
        )
    lines.append(dim("  Исключить: /group kick <ник> · Пригласить: /group invite <ник>"))
    return lines
