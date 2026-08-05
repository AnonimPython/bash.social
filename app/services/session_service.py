
#* Session tokens in Redis with TTL and per-user cap.
#/ Токены сессий в Redis с TTL и лимитом на пользователя.

from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.user import User
from app.security.crypto import new_session_token

#* Key prefixes for sessions. The index list lets us cap how many active
#* sessions one user may hold (see create_session / _trim_sessions).
#/ Префиксы ключей сессий. Список-индекс позволяет ограничивать число
#/ активных сессий одного пользователя (см. create_session / _trim_sessions).
SESSION_KEY = "sess:{}"
SESSION_INDEX = "user_sess:{}"


async def create_session(redis, user: User) -> str:
    token = new_session_token()
    await redis.set(SESSION_KEY.format(token), str(user.id), ex=settings.session_ttl)
    index = SESSION_INDEX.format(user.id)
    await redis.lpush(index, token)
    await redis.expire(index, settings.session_ttl)
    await _trim_sessions(redis, user.id)
    return token


async def _trim_sessions(redis, uid: int) -> None:
    """Cap active sessions per user: once the newest one is added, the oldest
    sessions are evicted from redis so a stolen token can't live forever.
    / Ограничивает число активных сессий: после добавления новой самые старые
    вытесняются из редиса, чтобы украденный токен не жил вечно.
    """
    index = SESSION_INDEX.format(uid)
    count = await redis.llen(index)
    while count > settings.max_sessions:
        oldest = await redis.rpop(index)
        if oldest is None:
            break
        await redis.delete(SESSION_KEY.format(oldest))
        count -= 1


async def destroy_session(redis, token: str) -> None:
    """Kill a session everywhere: the token itself and its slot in the index.
    / Уничтожает сессию везде: сам токен и его место в индексе.
    """
    uid = await redis.get(SESSION_KEY.format(token))
    await redis.delete(SESSION_KEY.format(token))
    if uid:
        await redis.lrem(SESSION_INDEX.format(int(uid)), 0, token)


async def session_user(db: AsyncSession, redis, token: str) -> User | None:
    if not token:
        return None
    uid = await redis.get(SESSION_KEY.format(token))
    if not uid:
        return None
    return await db.get(User, int(uid))
