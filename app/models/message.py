
#* Encrypted chat messages (dm/group).
#/ Зашифрованные сообщения чата (личные/групповые).

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


#* Message row. kind is dm or group; only one of receiver/group branches is set.
#/ Строка сообщения. kind = dm или group; заполнена только одна ветка receiver/group.
class Message(Base):

    __tablename__ = "messages"
    __table_args__ = (
        Index("ix_msg_peer_time", "peer_key", "created_at"),
        Index("ix_msg_group_time", "group_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    kind: Mapped[str] = mapped_column(String(8), default="dm")

    sender_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)

    #* Canonical dm key, e.g. "12:34" (min:max of the two user ids).
    #/ Канонический ключ лички, например "12:34" (мин:макс из двух id).
    peer_key: Mapped[str | None] = mapped_column(String(20), nullable=True)

    receiver_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )

    group_id: Mapped[int | None] = mapped_column(
        ForeignKey("groups.id"), nullable=True, index=True
    )

    text: Mapped[str] = mapped_column(Text)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    #* Null until the receiver opens the chat — that's the unread marker.
    #/ NULL пока получатель не откроет чат — это и есть метка непрочитанного.
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
