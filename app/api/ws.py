
#* WebSocket terminal endpoint with auth and presence.
#/ WebSocket-эндпоинт терминала с авторизацией и presence.

import json
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.cli.context import TermContext
from app.cli.dispatcher import dispatch
from app.config import settings
from app.database import session_factory
from app.i18n import default_lang, translate
from app.redis_client import redis_client
from app.realtime import manager
from app.security.websocket import origin_is_allowed
from app.services.session_service import session_user
from app.utils.ratelimit import check

logger = logging.getLogger("bashsocial.ws")

router = APIRouter()


@router.websocket("/ws")
async def terminal_ws(websocket: WebSocket):
    ip = _client_ip(websocket)

    if not origin_is_allowed(websocket, settings.allowed_origins):
        await websocket.close(code=1008)
        return

    if not await check(redis_client, f"rl:ws:{ip}", settings.ws_rate, settings.ws_window):
        logger.warning("WS rate limit hit from %s", ip)
        await websocket.close(code=1008)
        return

    await websocket.accept()
    uid: Optional[int] = None

    try:
        while True:
            raw = await websocket.receive_text()
            if len(raw) > settings.max_ws_message:
                await websocket.send_json(
                    {
                        "type": "err",
                        "text": translate("Сообщение слишком большое.", default_lang()),
                    }
                )
                continue

            try:
                data = json.loads(raw)
            except ValueError:
                await websocket.send_json(
                    {"type": "err", "text": translate("Некорректный JSON.", default_lang())}
                )
                continue
            if not isinstance(data, dict):
                await websocket.send_json(
                    {
                        "type": "err",
                        "text": translate(
                            "Некорректный формат сообщения.", default_lang()
                        ),
                    }
                )
                continue

            kind = data.get("type")

            if kind == "auth":
                new_uid = await _bind_socket(websocket, str(data.get("token") or ""))
                if new_uid != uid:
                    if uid is not None:
                        await manager.disconnect(uid, websocket)
                        await _drop_presence(uid)
                    uid = new_uid
                continue

            if kind == "cmd":
                ctx = TermContext(
                    redis=redis_client,
                    db_factory=session_factory,
                    manager=manager,
                    ip=ip,
                    token=str(data.get("token") or ""),
                )
                try:
                    result = await dispatch(ctx, str(data.get("input") or ""))
                except Exception:
                    logger.exception("WS command failed: %r", str(data.get("input"))[:100])
                    result = {
                        "lines": [
                            {
                                "style": "err",
                                "text": translate(
                                    "Внутренняя ошибка терминала. Попробуй ещё раз.",
                                    default_lang(),
                                ),
                            }
                        ]
                    }

                payload = {"type": "out", **result}
                if ctx.session_payload:
                    payload["session"] = ctx.session_payload

                if ctx.logout:
                    payload["logout"] = True
                    if uid is not None:
                        await manager.disconnect(uid, websocket)
                        await _drop_presence(uid)
                    uid = None

                await websocket.send_json(payload)
                continue

            await websocket.send_json(
                {"type": "err", "text": translate("Неизвестный тип сообщения.", default_lang())}
            )

    except WebSocketDisconnect:
        pass
    except Exception:
        logger.exception("WS connection error from %s", ip)
    finally:
        if uid is not None:
            await manager.disconnect(uid, websocket)
            await _drop_presence(uid)


#* Registers the socket for a user id so they receive realtime pushes.
#/ Привязывает сокет к пользователю, чтобы он получал живые сообщения.
async def _bind_socket(websocket: WebSocket, token: str) -> Optional[int]:
    async with session_factory() as db:
        user = await session_user(db, redis_client, token)

    if user is None:
        await websocket.send_json({"type": "auth_fail"})
        return None

    await manager.connect(user.id, websocket)
    await redis_client.sadd("presence:online", str(user.id))
    await websocket.send_json(
        {"type": "auth_ok", "me": {"nick": user.nick, "theme": user.theme}}
    )
    return user.id


async def _drop_presence(uid: int) -> None:
    if not manager.is_online(uid):
        await redis_client.srem("presence:online", str(uid))


def _client_ip(websocket: WebSocket) -> str:
    if websocket.client:
        return websocket.client.host or "0.0.0.0"
    return "0.0.0.0"
