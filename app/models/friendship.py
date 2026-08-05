
#* Symmetric friendship rows (pending/accepted).
#/ Симметричные связи дружбы (pending/accepted).

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


#* Symmetric friendship. The pair is stored canonical (min, max) to avoid dupes.
#/ Симметричная дружба. Пара хранится канонически (мин, макс), чтобы не было дублей.
class Friendship(Base):

    __tablename__ = "friendships"
    __table_args__ = (
        UniqueConstraint("user_id", "friend_id", name="uq_friendship_pair"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    friend_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    status: Mapped[str] = mapped_column(String(12), default="accepted")

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
