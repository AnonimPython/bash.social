
#* Permanent account deletion with full cleanup.
#/ Полное удаление аккаунта с очисткой всех данных.

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.friendship import Friendship
from app.models.group import Group, GroupMember
from app.models.message import Message
from app.models.user import User
from app.services.session_service import SESSION_INDEX, SESSION_KEY


#* Permanent account removal: data, relations and sessions, everywhere.
#/ Полное удаление аккаунта: данные, связи и сессии — везде, без остатка.
async def delete_account(db: AsyncSession, redis, user: User) -> None:
    uid = user.id

    #* Personal messages: sent and received disappear with the account.
    #/ Личные сообщения: отправленные и полученные исчезают вместе с аккаунтом.
    await db.execute(
        delete(Message).where(or_(Message.sender_id == uid, Message.receiver_id == uid))
    )

    #* Owned groups are destroyed with their memberships and messages.
    #/ Собственные группы уничтожаются вместе с участниками и перепиской.
    owned_ids = list(await db.scalars(select(Group.id).where(Group.owner_id == uid)))
    if owned_ids:
        await db.execute(delete(Message).where(Message.group_id.in_(owned_ids)))
        await db.execute(delete(GroupMember).where(GroupMember.group_id.in_(owned_ids)))
        await db.execute(delete(Group).where(Group.id.in_(owned_ids)))

    #* Memberships in other people's groups.
    #/ Участие в чужих группах.
    await db.execute(delete(GroupMember).where(GroupMember.user_id == uid))

    #* Friendships and the user row itself.
    #/ Дружеские связи и сама запись пользователя.
    await db.execute(
        delete(Friendship).where(
            or_(Friendship.user_id == uid, Friendship.friend_id == uid)
        )
    )
    await db.execute(delete(User).where(User.id == uid))
    await db.commit()

    #* Redis cleanup: chat state, presence, history, confirmations, sessions.
    #/ Очистка редиса: состояние чата, presence, история, подтверждения, сессии.
    await redis.delete(f"chat:user:{uid}", f"hist:{uid}", f"confirm:{uid}")
    await redis.srem("presence:online", str(uid))
    await _destroy_all_sessions(redis, uid)


async def _destroy_all_sessions(redis, uid: int) -> None:
    index = SESSION_INDEX.format(uid)
    while True:
        token = await redis.rpop(index)
        if token is None:
            break
        await redis.delete(SESSION_KEY.format(token))
    await redis.delete(index)
