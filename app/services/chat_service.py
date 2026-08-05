
#* Message storage, history and unread counters.
#/ Хранение сообщений, история и счётчики непрочитанного.

from datetime import datetime

from sqlalchemy import delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import CliError
from app.models.message import Message
from app.models.user import User
from app.security.crypto import decrypt_text, encrypt_text
from app.security.sanitize import sanitize_text
from app.services.block_service import has_block
from app.services.friendship_service import are_friends


def peer_key(a: int, b: int) -> str:
    return f"{min(a, b)}:{max(a, b)}"


def fmt_clock(dt) -> str:
    try:
        return dt.strftime("%H:%M")
    except (AttributeError, ValueError):
        return ""


def fmt_date(dt) -> str:
    try:
        return dt.strftime("%d.%m.%Y")
    except (AttributeError, ValueError):
        return ""


#* Decrypts a stored message for display. Text is encrypted at rest.
#/ Расшифровывает сообщение для показа. Текст хранится в БД в зашифрованном виде.
def message_text(msg: Message) -> str:
    return decrypt_text(msg.text)


#* DM send with recipient policy check. Errors stay server-side and honest.
#/ Отправка в личку с проверкой политики получателя. Ошибки остаются на сервере.
async def send_dm(db, manager, sender: User, receiver: User, text: str) -> Message:
    if await has_block(db, receiver.id, sender.id):
        raise CliError(
            f"«{receiver.nick}» заблокировал(а) тебя, поэтому писать ему(ей) нельзя."
        )
    if await has_block(db, sender.id, receiver.id):
        raise CliError(
            f"Ты заблокировал(а) «{receiver.nick}».",
            f"Разблокировать: /unblock {receiver.nick}",
        )

    if receiver.allow_messages == "nobody":
        raise CliError(f"«{receiver.nick}» запретил личные сообщения.")

    friends = await are_friends(db, sender.id, receiver.id)
    if receiver.allow_messages == "friends" and not friends:
        raise CliError(
            f"«{receiver.nick}» разрешает переписку только друзьям.",
            f"Добавь его: /adduser {receiver.nick}",
        )

    text = sanitize_text(text)

    msg = Message(
        kind="dm",
        sender_id=sender.id,
        peer_key=peer_key(sender.id, receiver.id),
        receiver_id=receiver.id,
        text=encrypt_text(text),
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    payload = {
        "type": "msg",
        "kind": "dm",
        "ref": msg.peer_key,
        "from": sender.nick,
        "text": text,
        "ts": fmt_clock(msg.created_at),
    }
    await manager.send_to_user(receiver.id, payload)
    return msg


async def send_group_message(db, manager, sender: User, group_id: int, text: str):
    text = sanitize_text(text)
    msg = Message(
        kind="group",
        sender_id=sender.id,
        group_id=group_id,
        text=encrypt_text(text),
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    member_ids = await group_member_ids(db, group_id)
    payload = {
        "type": "msg",
        "kind": "group",
        "ref": f"g:{group_id}",
        "from": sender.nick,
        "text": text,
        "ts": fmt_clock(msg.created_at),
    }
    await manager.send_to_members(member_ids, sender.id, payload)
    return msg


async def group_member_ids(db: AsyncSession, group_id: int) -> list[int]:
    from app.models.group import GroupMember

    rows = await db.execute(
        select(GroupMember.user_id).where(GroupMember.group_id == group_id)
    )
    return [row[0] for row in rows]


async def fetch_dm_history(db: AsyncSession, key: str, limit: int = 30):
    rows = await db.scalars(
        select(Message)
        .where(Message.kind == "dm", Message.peer_key == key)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
    )
    return list(reversed(rows.all()))


async def mark_dm_read(db: AsyncSession, uid: int, key: str) -> None:
    await db.execute(
        update(Message)
        .where(
            Message.kind == "dm",
            Message.receiver_id == uid,
            Message.peer_key == key,
            Message.read_at.is_(None),
        )
        .values(read_at=datetime.now())
    )
    await db.commit()


async def fetch_group_history(db: AsyncSession, group_id: int, limit: int = 30):
    rows = await db.scalars(
        select(Message)
        .where(Message.kind == "group", Message.group_id == group_id)
        .order_by(Message.created_at.desc(), Message.id.desc())
        .limit(limit)
    )
    return list(reversed(rows.all()))


#* Per-sender unread dm counts for the current user.
#/ Непрочитанные по отправителям для текущего пользователя.
async def unread_per_sender(db: AsyncSession, uid: int) -> dict[int, int]:
    rows = await db.execute(
        select(Message.sender_id, func.count())
        .where(
            Message.kind == "dm",
            Message.receiver_id == uid,
            Message.read_at.is_(None),
        )
        .group_by(Message.sender_id)
    )
    return {sender_id: count for sender_id, count in rows}


async def unread_dm_total(db: AsyncSession, uid: int) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(Message)
        .where(
            Message.kind == "dm",
            Message.receiver_id == uid,
            Message.read_at.is_(None),
        )
    )
    return count or 0


#* Deletes every DM message of a peer key. The chat stays usable afterwards.
#/ Удаляет все сообщения пары по ключу. Чат остаётся рабочим после этого.
async def clear_dm(db: AsyncSession, key: str) -> int:
    result = await db.execute(
        delete(Message).where(Message.kind == "dm", Message.peer_key == key)
    )
    await db.commit()
    return result.rowcount or 0


async def clear_group(db: AsyncSession, group_id: int) -> int:
    result = await db.execute(
        delete(Message).where(Message.kind == "group", Message.group_id == group_id)
    )
    await db.commit()
    return result.rowcount or 0
