
#* Group creation, membership and roles.
#/ Создание групп, участники и роли.

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import CliError
from app.models.group import Group, GroupMember
from app.models.message import Message
from app.models.user import User
from app.security import new_slug
from app.services.user_service import get_user_by_nick


async def create_group(db: AsyncSession, owner: User, name: str) -> Group:
    slug = await _unique_slug(db)
    group = Group(name=name, slug=slug, owner_id=owner.id)
    db.add(group)
    await db.flush()

    db.add(GroupMember(group_id=group.id, user_id=owner.id, role="owner"))
    await db.commit()
    await db.refresh(group)
    return group


async def join_group(db: AsyncSession, user: User, slug: str) -> Group:
    group = await group_by_slug(db, slug)
    if group is None:
        raise CliError(f"Группа с кодом «{slug}» не найдена.")

    if await role_of(db, user.id, group.id) is not None:
        raise CliError("Ты уже участник этой группы.")

    db.add(GroupMember(group_id=group.id, user_id=user.id, role="member"))
    await db.commit()
    return group


async def invite_group(db: AsyncSession, actor: User, group: Group, raw_nick: str) -> User:
    #* Only the creator may invite — a group is a private room, not a club.
    #/ Приглашать может только создатель — группа это личная комната, а не клуб.
    actor_role = await role_of(db, actor.id, group.id)
    if actor_role != "owner":
        raise CliError("Приглашать в группу может только её создатель.")

    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(f"Пользователь «{raw_nick}» не найден.")
    if target.id == actor.id:
        raise CliError("Нельзя пригласить самого себя.")

    if not target.allow_invites:
        raise CliError(f"«{target.nick}» запретил приглашения в группы.")

    if await role_of(db, target.id, group.id) is not None:
        raise CliError(f"«{target.nick}» уже в этой группе.")

    db.add(GroupMember(group_id=group.id, user_id=target.id, role="member"))
    await db.commit()
    return target


async def delete_group(db: AsyncSession, actor: User, group: Group) -> None:
    #* The creator can destroy the whole room: every message goes with it.
    #/ Создатель может уничтожить всю комнату: вместе с ней стираются все сообщения.
    actor_role = await role_of(db, actor.id, group.id)
    if actor_role != "owner":
        raise CliError("Удалить группу может только её создатель.")

    await db.execute(delete(Message).where(Message.group_id == group.id))
    await db.execute(delete(GroupMember).where(GroupMember.group_id == group.id))
    await db.execute(delete(Group).where(Group.id == group.id))
    await db.commit()


async def leave_group(db: AsyncSession, user: User, group: Group) -> None:
    await _delete_membership(db, user.id, group.id)


async def kick_group(db: AsyncSession, actor: User, group: Group, raw_nick: str) -> User:
    actor_role = await role_of(db, actor.id, group.id)
    if actor_role not in ("owner", "admin"):
        raise CliError("Только создатель или администратор может исключать участников.")

    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(f"Пользователь «{raw_nick}» не найден.")

    target_role = await role_of(db, target.id, group.id)
    if target_role is None:
        raise CliError(f"«{target.nick}» не участник этой группы.")
    if target_role == "owner":
        raise CliError("Нельзя исключить создателя группы.")
    if target.id == actor.id:
        raise CliError("Чтобы выйти из группы, используй /group leave")

    await _delete_membership(db, target.id, group.id)
    return target


async def rename_group(db: AsyncSession, actor: User, group: Group, name: str) -> None:
    actor_role = await role_of(db, actor.id, group.id)
    if actor_role != "owner":
        raise CliError("Переименовать группу может только её создатель.")

    group.name = name
    await db.commit()


async def _delete_membership(db: AsyncSession, uid: int, gid: int) -> None:
    row = await db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == gid, GroupMember.user_id == uid
        )
    )
    if row is not None:
        await db.delete(row)
        await db.commit()


async def role_of(db: AsyncSession, uid: int, gid: int) -> str | None:
    return await db.scalar(
        select(GroupMember.role).where(
            GroupMember.group_id == gid, GroupMember.user_id == uid
        )
    )


async def group_by_slug(db: AsyncSession, slug: str) -> Group | None:
    return await db.scalar(select(Group).where(Group.slug == slug))


async def group_by_id(db: AsyncSession, gid: int) -> Group | None:
    return await db.get(Group, gid)


async def group_members(db: AsyncSession, gid: int):
    rows = await db.execute(
        select(User.nick, GroupMember.role)
        .join(GroupMember, GroupMember.user_id == User.id)
        .where(GroupMember.group_id == gid)
        .order_by(User.nick)
    )
    return rows.all()


async def group_member_count(db: AsyncSession, gid: int) -> int:
    count = await db.scalar(
        select(func.count()).select_from(GroupMember).where(GroupMember.group_id == gid)
    )
    return count or 0


async def my_groups(db: AsyncSession, uid: int):
    rows = await db.execute(
        select(Group, GroupMember.role)
        .join(GroupMember, GroupMember.group_id == Group.id)
        .where(GroupMember.user_id == uid)
        .order_by(Group.created_at.desc())
    )
    return rows.all()


async def unread_group(db: AsyncSession, uid: int, gid: int) -> int:
    last_read = await db.scalar(
        select(GroupMember.last_read_id).where(
            GroupMember.group_id == gid, GroupMember.user_id == uid
        )
    )
    count = await db.scalar(
        select(func.count())
        .select_from(Message)
        .where(
            Message.kind == "group",
            Message.group_id == gid,
            Message.id > (last_read or 0),
            Message.sender_id != uid,
        )
    )
    return count or 0


async def mark_group_read(db: AsyncSession, uid: int, gid: int) -> None:
    max_id = await db.scalar(
        select(func.max(Message.id)).where(
            Message.kind == "group", Message.group_id == gid
        )
    )
    if max_id is None:
        return

    row = await db.scalar(
        select(GroupMember).where(
            GroupMember.group_id == gid, GroupMember.user_id == uid
        )
    )
    if row is not None:
        row.last_read_id = max_id
        await db.commit()


async def _unique_slug(db: AsyncSession) -> str:
    for _ in range(10):
        slug = new_slug()
        if await group_by_slug(db, slug) is None:
            return slug
    raise CliError("Не удалось сгенерировать код группы. Попробуй ещё раз.")
