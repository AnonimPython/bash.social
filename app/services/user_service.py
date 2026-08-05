
#* User queries: by nick, listing, search.
#/ Запросы пользователей: по нику, списки, поиск.

import math

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User


async def get_user_by_nick(db: AsyncSession, nick: str) -> User | None:
    return await db.scalar(select(User).where(User.nick == nick))


async def list_users(db: AsyncSession, page: int):
    per = settings.page_size
    total = await db.scalar(select(func.count()).select_from(User))
    rows = await db.scalars(
        select(User).order_by(User.nick).offset((page - 1) * per).limit(per)
    )
    return rows.all(), total or 0


async def search_users(db: AsyncSession, term: str, page: int):
    per = settings.page_size
    like = f"%{term}%"
    total = await db.scalar(
        select(func.count()).select_from(User).where(User.nick.ilike(like))
    )
    rows = await db.scalars(
        select(User)
        .where(User.nick.ilike(like))
        .order_by(User.nick)
        .offset((page - 1) * per)
        .limit(per)
    )
    return rows.all(), total or 0


def pages_for(total: int) -> int:
    return max(1, math.ceil(total / settings.page_size))
