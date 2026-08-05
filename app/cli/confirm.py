
#* Pending-action confirmation (/y /n) stored in Redis.
#/ Подтверждение действий (/y /n) с хранением в Redis.

import json

from app.config import settings

#* Pending-action confirmation, e.g. /delete_account → /y or /n.
#/ Подтверждение ожидающего действия, например /delete_account → /y или /n.
#* Key maps the action request to the user; the value holds action payload.
#/ Ключ привязан к пользователю, в значении лежит описание действия.
KEY = "confirm:{}"


async def request(redis, uid: int, action: str, **extra) -> None:
    payload = json.dumps({"action": action, **extra}, ensure_ascii=False)
    await redis.set(KEY.format(uid), payload, ex=settings.confirm_ttl)


async def peek(redis, uid: int) -> dict | None:
    raw = await redis.get(KEY.format(uid))
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return None


async def resolve(redis, uid: int) -> dict | None:
    """Returns and clears the pending action (only once).
    / Возвращает и очищает ожидающее действие (только один раз).
    """
    pending = await peek(redis, uid)
    if pending is not None:
        await redis.delete(KEY.format(uid))
    return pending
