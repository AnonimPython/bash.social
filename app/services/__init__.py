
#* Business logic services.
#/ Сервисы бизнес-логики.

from app.services import (
    auth_service,
    chat_service,
    friendship_service,
    group_service,
    settings_service,
    user_service,
)

#* Services stay framework-free: they take db/redis explicitly.
#? Сервисы не зависят от фреймворка: db/redis передаются явно.
