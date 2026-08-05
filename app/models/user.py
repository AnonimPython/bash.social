
#* User account and preferences.
#/ Учётная запись пользователя и настройки.

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


#* Core user entity: credentials plus per-account preferences.
#/ Основная сущность пользователя: учётные данные и настройки аккаунта.
class User(Base):

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    nick: Mapped[str] = mapped_column(String(15), unique=True, index=True)

    password_hash: Mapped[str] = mapped_column(String(255))

    theme: Mapped[str] = mapped_column(String(24), default="kali")

    #* UI language: "ru" or "en". Set via /language or /settings set lang.
    #/ Язык интерфейса: "ru" или "en". Задаётся через /language или /settings set lang.
    lang: Mapped[str] = mapped_column(String(5), default="ru")

    #* Realtime notifications for incoming messages (client-side rendering).
    #/ Живые уведомления о входящих сообщениях (рисует клиент).
    notifications: Mapped[bool] = mapped_column(Boolean, default=True)

    allow_messages: Mapped[str] = mapped_column(String(12), default="friends")

    allow_invites: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


#! password_hash никогда не должен утекать за пределы сервисного слоя.
