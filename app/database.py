
#* Async SQLAlchemy engine, session factory and declarative base.
#/ Асинхронный движок SQLAlchemy, фабрика сессий и декларативная база.

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings


#* Declarative base every model inherits from.
#/ Декларативная база, от которой наследуются все модели.
class Base(DeclarativeBase):
    pass


engine = create_async_engine(settings.database_url, pool_pre_ping=True)


session_factory = async_sessionmaker(engine, expire_on_commit=False)


#* Creates all tables on startup. For production switch to alembic migrations.
#? TODO: заменить create_all на alembic, когда пойдут миграции схемы.
async def init_db() -> None:
    import app.models  # noqa: F401  (регистрирует модели в Base.metadata)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
