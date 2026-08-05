
#* Test fixtures: in-memory redis, session factory, stub manager.
#/ Фикстуры тестов: редис в памяти, фабрика сессий, стаб менеджера.

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.cli.context import TermContext
from app.database import Base


#* In-memory redis stand-in with only the commands the app uses.
#/ Заглушка редиса в памяти: только те команды, что использует приложение.
class FakeRedis:
    def __init__(self):
        self.data = {}
        self.sets = {}

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, ex=None):
        self.data[key] = value

    async def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)

    async def incr(self, key):
        self.data[key] = int(self.data.get(key, 0)) + 1
        return self.data[key]

    async def expire(self, key, seconds):
        pass

    async def lpush(self, key, value):
        self.data.setdefault(key, []).insert(0, value)

    async def ltrim(self, key, start, stop):
        if key in self.data:
            self.data[key] = self.data[key][: stop + 1]

    async def lrange(self, key, start, stop):
        lst = self.data.get(key, [])
        if stop < 0:
            stop = len(lst) - 1
        return lst[start : stop + 1]

    async def llen(self, key):
        return len(self.data.get(key, []))

    async def rpop(self, key):
        lst = self.data.get(key)
        if not lst:
            return None
        return lst.pop()

    async def lrem(self, key, count, value):
        lst = self.data.get(key)
        if lst is None:
            return
        self.data[key] = [v for v in lst if v != value]

    async def sadd(self, key, member):
        self.sets.setdefault(key, set()).add(str(member))

    async def srem(self, key, member):
        self.sets.get(key, set()).discard(str(member))

    async def smembers(self, key):
        return set(self.sets.get(key, set()))


#* Captures realtime pushes instead of opening real sockets.
#/ Запоминает живые отправки вместо открытия настоящих сокетов.
class StubManager:
    def __init__(self):
        self.sent = []

    def is_online(self, uid):
        return False

    async def send_to_user(self, uid, payload):
        self.sent.append(("user", uid, payload))

    async def send_to_members(self, member_ids, skip_id, payload):
        self.sent.append(("group", list(member_ids), skip_id, payload))


@pytest.fixture
async def env():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    maker = async_sessionmaker(engine, expire_on_commit=False)
    redis = FakeRedis()
    manager = StubManager()

    def make_ctx(ip="10.0.0.1", token=None):
        return TermContext(
            redis=redis, db_factory=maker, manager=manager, ip=ip, token=token
        )

    yield make_ctx, redis, manager
    await engine.dispose()
