
#* Registration and two-step login.
#/ Регистрация и двухшаговый вход.

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.exceptions import CliError
from app.models.user import User
from app.security.crypto import hash_password, verify_password
from app.services.session_service import create_session
from app.utils.ratelimit import check
from app.utils.validators import validate_nick, validate_password

#* Key prefix for a login that awaits the second step (/login → /password).
#/ Префикс ключа входа, ожидающего второго шага (/login → /password).
LOGIN_KEY = "login:{}"


async def register_user(db: AsyncSession, redis, nick: str, password: str, ip: str):
    if not settings.register_enabled:
        raise CliError("Регистрация временно отключена.")

    nick = validate_nick(nick)
    validate_password(password)
    _reject_nick_in_password(nick, password)

    if not await check(redis, f"rl:register:{ip}", settings.register_rate, settings.register_window):
        raise CliError("Слишком много регистраций с этого адреса. Подожди немного.")

    existing = await db.scalar(select(User).where(User.nick == nick))
    if existing is not None:
        raise CliError(f"Ник «{nick}» уже занят. Придумай другой.")

    user = User(
        nick=nick,
        password_hash=hash_password(password),
        theme=settings.default_theme,
        lang=settings.default_lang,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = await create_session(redis, user)
    return user, token


async def start_login(redis, ip: str, raw_nick: str) -> str:
    nick = validate_nick(raw_nick)

    if not await check(redis, f"rl:login:{ip}", settings.login_rate, settings.login_window):
        raise CliError("Слишком много попыток входа. Подожди минуту.")

    await redis.set(LOGIN_KEY.format(ip), nick, ex=settings.login_window)
    return nick


async def finish_login(db: AsyncSession, redis, ip: str, password: str):
    if not await check(redis, f"rl:pass:{ip}", settings.password_rate, settings.password_window):
        raise CliError("Слишком много неудачных попыток. Подожди 5 минут.")

    nick = await redis.get(LOGIN_KEY.format(ip))
    if not nick:
        raise CliError("Нет ожидающего входа. Сначала: /login <ник>")

    user = await db.scalar(select(User).where(User.nick == nick))
    if user is None or not verify_password(user.password_hash, password):
        raise CliError("Неверный пароль. Попробуй ещё раз.")

    await redis.delete(LOGIN_KEY.format(ip))
    token = await create_session(redis, user)
    return user, token


def _reject_nick_in_password(nick: str, password: str) -> None:
    #* The nick is public, so putting it in the password makes it guessable.
    #/ Ник публичный, поэтому ник в пароле делает пароль угадываемым.
    if nick.lower() in password.lower():
        raise CliError(
            "Пароль не должен содержать ник.",
            "Придумай более надёжный пароль.",
        )
