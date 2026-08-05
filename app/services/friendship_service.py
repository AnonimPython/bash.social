
#* Friend requests and friendship queries.
#/ Заявки в друзья и запросы дружбы.

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import CliError
from app.models.friendship import Friendship
from app.models.user import User
from app.services.user_service import get_user_by_nick

#* Friendship states: a request stays "pending" until the target accepts.
#/ Состояния дружбы: заявка остаётся "pending", пока её не примут.
STATUS_PENDING = "pending"
STATUS_ACCEPTED = "accepted"


#* Pending requests are stored as (requester, target) to keep the direction.
#* Accepted rows are symmetric, so the canonical form never matters for them.
#/ Заявки хранятся как (отправитель, получатель), чтобы знать направление.
#/ Принятые связи симметричны, поэтому каноническая форма им не важна.
def canonical(a: int, b: int) -> tuple[int, int]:
    return (a, b) if a < b else (b, a)


async def pair_row(db: AsyncSession, a: int, b: int):
    return await db.scalar(
        select(Friendship).where(
            or_(
                and_(Friendship.user_id == a, Friendship.friend_id == b),
                and_(Friendship.user_id == b, Friendship.friend_id == a),
            )
        )
    )


async def are_friends(db: AsyncSession, a: int, b: int) -> bool:
    row = await pair_row(db, a, b)
    return row is not None and row.status == STATUS_ACCEPTED


#* Sends a friend request. Only the target's acceptance makes the pair real.
#/ Отправляет заявку в друзья. Настоящей пара становится после принятия.
async def send_request(db: AsyncSession, me: User, raw_nick: str) -> User:
    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(
            f"Пользователь «{raw_nick}» не найден.",
            "Проверь ник: /find <часть ника>",
        )
    if target.id == me.id:
        raise CliError("Нельзя отправить заявку самому себе.")

    row = await pair_row(db, me.id, target.id)
    if row is not None and row.status == STATUS_ACCEPTED:
        raise CliError(f"«{target.nick}» уже у тебя в списке друзей.")
    if row is not None and row.status == STATUS_PENDING:
        if row.user_id == me.id:
            raise CliError(f"Ты уже отправил(а) заявку «{target.nick}». Ждём ответа.")
        raise CliError(
            f"У тебя уже есть заявка от «{target.nick}».",
            f"Принять: /accept {target.nick} · Отклонить: /reject {target.nick}",
        )

    db.add(
        Friendship(user_id=me.id, friend_id=target.id, status=STATUS_PENDING)
    )
    await db.commit()
    return target


#* Accepts an incoming request; only the target of a pending row may accept.
#/ Принимает входящую заявку; принять может только адресат pending-строки.
async def accept_request(db: AsyncSession, me: User, raw_nick: str) -> User:
    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(f"Пользователь «{raw_nick}» не найден.")
    if target.id == me.id:
        raise CliError("Нельзя принять собственную заявку.")

    row = await pair_row(db, me.id, target.id)
    if row is None or row.status != STATUS_PENDING:
        raise CliError(f"Нет входящей заявки от «{target.nick}».")
    if row.user_id == me.id:
        raise CliError(
            f"Заявку «{target.nick}» отправил ты сам — дождись её принятия."
        )

    row.status = STATUS_ACCEPTED
    await db.commit()
    return target


#* Declines an incoming request and removes the pending row.
#/ Отклоняет входящую заявку и удаляет pending-строку.
async def reject_request(db: AsyncSession, me: User, raw_nick: str) -> User:
    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(f"Пользователь «{raw_nick}» не найден.")

    row = await pair_row(db, me.id, target.id)
    if row is None or row.status != STATUS_PENDING:
        raise CliError(f"Нет входящей заявки от «{target.nick}».")
    if row.user_id == me.id:
        raise CliError(f"Заявку «{target.nick}» отправил ты сам — её нечем отклонять.")

    await db.delete(row)
    await db.commit()
    return target


#* Removes an accepted friend, or cancels your own pending request.
#/ Удаляет принятого друга или отменяет собственную ожидающую заявку.
async def remove_friend(db: AsyncSession, me: User, raw_nick: str) -> User:
    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(f"Пользователь «{raw_nick}» не найден.")

    row = await pair_row(db, me.id, target.id)
    if row is None:
        raise CliError(f"«{target.nick}» нет в твоём списке друзей.")

    if row.status == STATUS_ACCEPTED or (
        row.status == STATUS_PENDING and row.user_id == me.id
    ):
        await db.delete(row)
        await db.commit()
        return target

    raise CliError(f"«{target.nick}» нет в твоём списке друзей.")


#* Only accepted pairs count as friends everywhere.
#/ Только принятые пары считаются друзьями во всех местах.
async def friend_ids_of(db: AsyncSession, uid: int) -> set[int]:
    rows = await db.execute(
        select(Friendship.user_id, Friendship.friend_id).where(
            Friendship.status == STATUS_ACCEPTED,
            or_(Friendship.user_id == uid, Friendship.friend_id == uid),
        )
    )
    ids: set[int] = set()
    for a, b in rows:
        ids.add(a)
        ids.add(b)
    ids.discard(uid)
    return ids


async def friends_count(db: AsyncSession, uid: int) -> int:
    return len(await friend_ids_of(db, uid))


#* Users who are friends with the given uid.
#/ Пользователи, которые дружат с данным uid.
async def list_friends(db: AsyncSession, uid: int, page: int):
    per = settings.page_size
    total = await friends_count(db, uid)
    rows = await db.scalars(
        select(User)
        .join(
            Friendship,
            and_(
                Friendship.status == STATUS_ACCEPTED,
                or_(
                    (Friendship.user_id == uid) & (Friendship.friend_id == User.id),
                    (Friendship.friend_id == uid) & (Friendship.user_id == User.id),
                ),
            ),
        )
        .order_by(User.nick)
        .offset((page - 1) * per)
        .limit(per)
    )
    return rows.all(), total


#* Pending requests sent to this user: the requesters.
#/ Входящие заявки этому пользователю: те, кто их отправил.
async def incoming_requests(db: AsyncSession, uid: int) -> list[User]:
    rows = await db.scalars(
        select(User)
        .join(Friendship, Friendship.user_id == User.id)
        .where(
            Friendship.friend_id == uid,
            Friendship.status == STATUS_PENDING,
        )
        .order_by(User.nick)
    )
    return rows.all()


#* Pending requests sent by this user: the waiting targets.
#/ Исходящие заявки этого пользователя: те, кто ещё не ответил.
async def outgoing_requests(db: AsyncSession, uid: int) -> list[User]:
    rows = await db.scalars(
        select(User)
        .join(Friendship, Friendship.friend_id == User.id)
        .where(
            Friendship.user_id == uid,
            Friendship.status == STATUS_PENDING,
        )
        .order_by(User.nick)
    )
    return rows.all()


#* Number of unanswered requests waiting for this user.
#/ Сколько заявок ждёт ответа от этого пользователя.
async def pending_incoming_count(db: AsyncSession, uid: int) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(Friendship)
        .where(
            Friendship.friend_id == uid,
            Friendship.status == STATUS_PENDING,
        )
    )
    return count or 0
