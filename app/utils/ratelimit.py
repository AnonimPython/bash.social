
#* Sliding-ish fixed window counter stored in redis.
#/ Счётчик фиксированного окна, хранится в редисе.


async def check(redis, key: str, limit: int, window: int) -> bool:
    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, window)
    return count <= limit


async def reset(redis, key: str) -> None:
    await redis.delete(key)
