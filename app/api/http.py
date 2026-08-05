
#* HTTP endpoints: me, commands, fallback command transport.
#/ HTTP-эндпоинты: me, команды, запасной транспорт команд.

import logging

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.cli.context import TermContext, build_prompt, load_chat
from app.cli.dispatcher import dispatch
from app.cli.registry import REGISTERED
from app.config import settings
from app.database import session_factory
from app.i18n import default_lang, translate
from app.redis_client import redis_client
from app.realtime import manager
from app.services.session_service import session_user

logger = logging.getLogger("bashsocial.http")

router = APIRouter()


class CommandIn(BaseModel):
    input: str = Field("", max_length=settings.max_input)
    token: str = ""


def _ip_of(request: Request) -> str:
    if request.client:
        return request.client.host or "0.0.0.0"
    return "0.0.0.0"


def _bearer_token(request: Request) -> str:
    """Session token from the Authorization header (Bearer), falling back to
    the legacy ?token= query param used by older clients.
    / Токен сессии из заголовка Authorization (Bearer) с запасным вариантом
    ?token= для старых клиентов.
    """
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return request.query_params.get("token", "")


@router.get("/api/me")
async def api_me(request: Request, token: str = ""):
    token = _bearer_token(request) or token
    user = None
    chat = None
    if token:
        async with session_factory() as db:
            user = await session_user(db, redis_client, token)
        if user is not None:
            chat = await load_chat(redis_client, user.id)

    if user is None:
        return {
            "me": None,
            "prompt": "guest@bash.social:~$",
            "chat": None,
            "theme": settings.default_theme,
            "lang": default_lang(),
        }

    return {
        "me": {"nick": user.nick, "theme": user.theme},
        "prompt": build_prompt(user.nick, chat),
        "chat": chat,
        "theme": user.theme,
        "lang": user.lang,
        "notifications": bool(user.notifications),
    }


#* Command metadata used by tab-completion and the live hint. usage/help are
#* translated for the requested language so the client hint follows the UI.
#/ Метаданные команд для автодополнения и живой подсказки. usage/help переводятся
#/ под запрошенный язык, чтобы подсказка клиента следовала за интерфейсом.
@router.get("/api/commands")
async def api_commands(lang: str = ""):
    return [
        {
            "name": cmd.name,
            "aliases": list(cmd.aliases),
            "usage": translate(cmd.usage, lang),
            "help": translate(cmd.help, lang),
        }
        for cmd in REGISTERED
    ]


#* Fallback transport: same dispatch, plain HTTP instead of websocket.
#/ Запасной транспорт: тот же диспетчер, но через HTTP вместо вебсокета.
@router.post("/api/command")
async def api_command(body: CommandIn, request: Request):
    ctx = TermContext(
        redis=redis_client,
        db_factory=session_factory,
        manager=manager,
        ip=_ip_of(request),
        token=body.token,
    )
    try:
        result = await dispatch(ctx, body.input)
    except Exception:
        #* The user never sees internals; the dispatcher already turned
        #* expected errors into CliError lines.
        #/ Пользователь не видит внутренностей: ожидаемые ошибки диспетчер
        #/ уже превращает в строки CliError.
        logger.exception("HTTP command failed: %r", body.input[:100])
        result = {
            "lines": [
                {
                    "style": "err",
                    "text": translate(
                        "Внутренняя ошибка терминала. Попробуй ещё раз.", default_lang()
                    ),
                }
            ]
        }
    payload = {"type": "out", **result}
    if ctx.session_payload:
        payload["session"] = ctx.session_payload
    if ctx.logout:
        payload["logout"] = True
    return payload
