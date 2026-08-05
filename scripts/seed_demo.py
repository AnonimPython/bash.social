
#* Demo data: two friends with a ready-made chat history for manual testing.
#* Run from the host: BS_DATABASE_URL=postgresql+asyncpg://bs:bs@localhost:5433/bashsocial
#* python3 scripts/seed_demo.py  (или через docker compose exec app python3 scripts/seed_demo.py)
#/ Демо-данные: два друга с готовой перепиской для ручного тестирования.
#/ Запуск с хоста: BS_DATABASE_URL=postgresql+asyncpg://bs:bs@localhost:5433/bashsocial
#/ python3 scripts/seed_demo.py (или через docker compose exec app python3 scripts/seed_demo.py)

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select

from app.database import session_factory
from app.models.friendship import Friendship
from app.models.message import Message
from app.models.user import User
from app.security.crypto import encrypt_text, hash_password
from app.services.chat_service import peer_key

#* The two demo accounts (nick must be 5-15 chars, latin/digits/underscore).
#/ Два демо-аккаунта (ник: 5-15 символов, латиница/цифры/подчёркивание).
DEMO_USERS = [
    {"nick": "alice99", "password": "secret123"},
    {"nick": "bob007", "password": "secret123"},
]

#* Scripted conversation. "unread": True means the receiver hasn't opened it yet.
#/ Заготовленная переписка. unread: True — получатель ещё не открыл чат.
CONVERSATION = [
    ("alice99", "bob007", "Привет, Боб! Рад что ты на связи.", False),
    ("alice99", "bob007", "Слушай, тут можно отключить уведомления: /settings set notifications off.", False),
    ("bob007", "alice99", "Красота. А как вызвать список команд?", False),
    ("alice99", "bob007", "Просто набери /help", False),
    ("bob007", "alice99", "Спасибо! Теперь попробую очистить историю чата через /clear_chat", False),
    ("bob007", "alice99", "Проверь потом /ls my_users — там теперь видно, кто онлайн.", True),
    ("alice99", "bob007", "Согласен, очень удобно.", True),
]


async def _nick_id(session, nick: str) -> int:
    user = await session.scalar(select(User).where(User.nick == nick))
    if user is None:
        raise SystemExit(f"Ошибка: пользователь «{nick}» не создан.")
    return user.id


#* Removes demo users and their rows, so the script is safe to re-run.
#/ Удаляет демо-пользователей и их записи, чтобы скрипт можно было повторять.
async def _clean(session) -> None:
    ids: list[int] = []
    for spec in DEMO_USERS:
        user = await session.scalar(select(User).where(User.nick == spec["nick"]))
        if user is not None:
            ids.append(user.id)

    if ids:
        await session.execute(delete(Message).where(Message.sender_id.in_(ids)))
        await session.execute(delete(Message).where(Message.receiver_id.in_(ids)))
        await session.execute(
            delete(Friendship).where(
                Friendship.user_id.in_(ids) | Friendship.friend_id.in_(ids)
            )
        )
        await session.execute(delete(User).where(User.id.in_(ids)))
        await session.commit()
        print("Старые демо-данные удалены / Old demo data removed.")


#* Creates the users, the friendship and the conversation in order.
#/ Создаёт пользователей, дружбу и переписку по порядку.
async def _seed(session) -> None:
    users: dict[str, User] = {}
    for spec in DEMO_USERS:
        user = User(
            nick=spec["nick"],
            password_hash=hash_password(spec["password"]),
            theme="kali",
            lang="ru",
            allow_messages="friends",
            allow_invites=True,
        )
        session.add(user)
        await session.flush()
        users[spec["nick"]] = user
        print(f"Создан пользователь / created: {user.nick} (id={user.id})")

    a_id = users["alice99"].id
    b_id = users["bob007"].id

    session.add(
        Friendship(user_id=min(a_id, b_id), friend_id=max(a_id, b_id), status="accepted")
    )
    print("Дружба установлена / friendship created.")

    key = peer_key(a_id, b_id)
    base = datetime.now(timezone.utc) - timedelta(minutes=len(CONVERSATION))

    #* Unread messages get a later timestamp so they land at the top of the chat.
    #/ Непрочитанным сообщениям ставим время попозже, чтобы они были вверху чата.
    for i, (sender_nick, receiver_nick, text, unread) in enumerate(CONVERSATION):
        sender = users[sender_nick]
        receiver = users[receiver_nick]
        created = base + timedelta(minutes=i + 1)
        session.add(
            Message(
                kind="dm",
                sender_id=sender.id,
                peer_key=key,
                receiver_id=receiver.id,
                text=encrypt_text(text),
                created_at=created,
                read_at=None if unread else created,
            )
        )

    await session.commit()
    print(f"Добавлено сообщений / messages added: {len(CONVERSATION)}")


async def main() -> None:
    async with session_factory() as session:
        await _clean(session)
        await _seed(session)

    print()
    print("Готово / Done. Войди в терминал http://localhost:8000")
    print("  alice99 / secret123")
    print("  bob007  / secret123")
    print("Проверь: /ls unread · /ls my_users · /contact <ник> · /clear_chat ·")
    print("  /block (подтверди /y) · /unblock · /language · /settings set notifications off.")


if __name__ == "__main__":
    asyncio.run(main())
