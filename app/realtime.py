
#* WebSocket connection manager and realtime fan-out.
#/ Менеджер WebSocket-соединений и живая рассылка сообщений.

from __future__ import annotations

from fastapi import WebSocket


#* Fans out realtime messages to all sockets of a given user.
#/ Раздаёт живые сообщения по всем сокетам конкретного пользователя.
class ConnectionManager:

    def __init__(self):
        self._conns: dict[int, set[WebSocket]] = {}

    def is_online(self, uid: int) -> bool:
        return bool(self._conns.get(uid))

    async def connect(self, uid: int, ws: WebSocket) -> None:
        self._conns.setdefault(uid, set()).add(ws)

    async def disconnect(self, uid: int, ws: WebSocket) -> None:
        conns = self._conns.get(uid)
        if not conns:
            return
        conns.discard(ws)
        if not conns:
            self._conns.pop(uid, None)

    async def send_to_user(self, uid: int, payload: dict) -> None:
        for ws in list(self._conns.get(uid, ())):
            try:
                await ws.send_json(payload)
            except Exception:
                pass

    async def send_to_members(self, member_ids, skip_id: int, payload: dict) -> None:
        for uid in member_ids:
            if uid == skip_id:
                continue
            await self.send_to_user(uid, payload)


#* Process-wide singleton manager.
#/ Процессный синглтон менеджера соединений.
manager = ConnectionManager()
