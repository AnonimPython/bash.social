
#* Terminal session context and chat persistence in Redis.
#/ Контекст сессии терминала и сохранение чата в Redis.

import json
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Optional


HOST = "bash.social"


#* Prompt that mimics a real shell, e.g. alex@bash.social:team/$
#/ Приглашение как в настоящем шелле, например alex@bash.social:team/$
def build_prompt(nick: Optional[str], chat: Optional[dict]) -> str:
    if not nick:
        return f"guest@{HOST}:~$"
    if not chat:
        return f"{nick}@{HOST}:~$"
    return f"{nick}@{HOST}:{chat.get('name', '?')}$"


async def load_chat(redis, uid: int) -> Optional[dict]:
    raw = await redis.get(f"chat:user:{uid}")
    if not raw:
        return None
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return None


async def save_chat(redis, uid: int, chat: Optional[dict]) -> None:
    key = f"chat:user:{uid}"
    if chat is None:
        await redis.delete(key)
        return
    await redis.set(key, json.dumps(chat, ensure_ascii=False), ex=30 * 24 * 3600)


@dataclass
class TermContext:
    redis: object
    db_factory: object
    manager: object
    ip: str
    token: Optional[str] = None
    user: Optional[object] = None
    chat: Optional[dict] = None
    cmd: Optional[object] = None
    theme: Optional[str] = None
    lang: Optional[str] = None
    session_payload: Optional[dict] = None
    logout: bool = False

    #* Shortcut: async with ctx.open_db() as db: ...
    #/ Короткая запись: async with ctx.open_db() as db: ...
    @asynccontextmanager
    async def open_db(self):
        async with self.db_factory() as session:
            yield session
