
#* Directional user blocking: block/unblock, queries and checks.
#/ Направленные блокировки пользователей: блок/разблокировка, запросы и проверки.
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import CliError
from app.models.block import Block
from app.models.user import User
from app.services.user_service import get_user_by_nick


#* True when blocker_id has blocked blocked_id (directional).
#/ Истина, если blocker_id заблокировал blocked_id (направленно).
async def has_block(db: AsyncSession, blocker_id: int, blocked_id: int) -> bool:
    row = await db.scalar(
        select(Block.id).where(
            Block.user_id == blocker_id, Block.blocked_id == blocked_id
        )
    )
    return row is not None


#* Idempotent block: inserts a row unless it already exists.
#/ Идемпотентная блокировка: добавляет запись, если её ещё нет.
async def block_user(db: AsyncSession, me: User, target: User) -> User:
    row = await db.scalar(
        select(Block).where(Block.user_id == me.id, Block.blocked_id == target.id)
    )
    if row is None:
        db.add(Block(user_id=me.id, blocked_id=target.id))
        await db.commit()
    return target


#* Removes a block; raises when the user was never blocked.
#/ Снимает блокировку; ошибка, если пользователь не был заблокирован.
async def unblock_user(db: AsyncSession, me: User, target: User) -> User:
    row = await db.scalar(
        select(Block).where(Block.user_id == me.id, Block.blocked_id == target.id)
    )
    if row is None:
        raise CliError(f"«{target.nick}» нет в твоём чёрном списке.")
    await db.delete(row)
    await db.commit()
    return target


#* Looks the user up by nick, rejecting self-application with a clear error.
#/ Ищет пользователя по нику, запрещая применять команду к самому себе.
async def resolve_target(db: AsyncSession, raw_nick: str, me: User) -> User:
    target = await get_user_by_nick(db, raw_nick)
    if target is None:
        raise CliError(
            f"Пользователь «{raw_nick}» не найден.",
            "Проверь ник: /find <часть ника>",
        )
    if target.id == me.id:
        raise CliError("Нельзя применить это к самому себе.")
    return target
