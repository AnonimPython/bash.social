
#* Per-account settings: privacy and language.
#/ Настройки аккаунта: приватность и язык.

from sqlalchemy.ext.asyncio import AsyncSession

from app.exceptions import CliError
from app.models.user import User

ALLOWED_MESSAGES = ("everyone", "friends", "nobody")
ALLOWED_LANGS = ("ru", "en")


async def get_settings(user: User) -> dict:
    return {
        "allow_messages": user.allow_messages,
        "allow_invites": "on" if user.allow_invites else "off",
        "lang": user.lang,
        "notifications": "on" if user.notifications else "off",
    }


async def set_setting(db: AsyncSession, user: User, key: str, value: str) -> str:
    key = key.strip().lower()
    value = value.strip().lower()

    if key == "allow_messages":
        if value not in ALLOWED_MESSAGES:
            raise CliError("Значение allow_messages: everyone | friends | nobody.")
        user.allow_messages = value
        await db.commit()
        return f"allow_messages = {value}"

    if key == "allow_invites":
        if value in ("on", "true", "1", "yes"):
            user.allow_invites = True
        elif value in ("off", "false", "0", "no"):
            user.allow_invites = False
        else:
            raise CliError("Значение allow_invites: on | off.")
        await db.commit()
        return f"allow_invites = {value}"

    if key == "lang":
        if value not in ALLOWED_LANGS:
            raise CliError("Значение lang: ru | en.")
        user.lang = value
        await db.commit()
        return f"lang = {value}"

    if key == "notifications":
        if value in ("on", "true", "1", "yes"):
            user.notifications = True
        elif value in ("off", "false", "0", "no"):
            user.notifications = False
        else:
            raise CliError("Значение notifications: on | off.")
        await db.commit()
        return f"notifications = {value}"

    raise CliError(
        f"Неизвестная настройка «{key}».",
        "Список настроек: /settings help",
    )
