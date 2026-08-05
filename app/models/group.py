
#* Chat groups and their members.
#/ Группы чата и их участники.

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


#* A chat room. The slug doubles as a join link (/group join <slug>).
#/ Комната. Слаг выступает в роли ссылки-приглашения (/group join <slug>).
class Group(Base):

    __tablename__ = "groups"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(40))

    slug: Mapped[str] = mapped_column(String(8), unique=True, index=True)

    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


#* Membership with per-member read cursor for unread group counters.
#/ Участие с указателем прочитанного для счётчиков непрочитанного в группах.
class GroupMember(Base):

    __tablename__ = "group_members"
    __table_args__ = (
        UniqueConstraint("group_id", "user_id", name="uq_group_member"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), index=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    role: Mapped[str] = mapped_column(String(12), default="member")

    last_read_id: Mapped[int] = mapped_column(default=0)

    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
