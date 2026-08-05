
#* Shared async Redis client singleton.
#/ Общий асинхронный клиент Redis (синглтон).

import redis.asyncio as aioredis

from app.config import settings


#* Async redis client shared by sessions, rate limits and presence.
#/ Общий асинхронный клиент редиса: сессии, лимиты и онлайн-статусы.
redis_client = aioredis.from_url(settings.redis_url, decode_responses=True)
