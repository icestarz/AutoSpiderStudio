from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from config.settings import get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url, echo=settings.debug)

async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await _ensure_task_schedule_columns(conn)


async def _ensure_task_schedule_columns(conn):
    try:
        result = await conn.exec_driver_sql("PRAGMA table_info(tasks)")
        columns = {row[1] for row in result.fetchall()}
        if "schedule_enabled" not in columns:
            await conn.exec_driver_sql("ALTER TABLE tasks ADD COLUMN schedule_enabled BOOLEAN DEFAULT 0")
        if "schedule_config" not in columns:
            await conn.exec_driver_sql("ALTER TABLE tasks ADD COLUMN schedule_config JSON DEFAULT '{}' ")
        if "recent_run_at" not in columns:
            await conn.exec_driver_sql("ALTER TABLE tasks ADD COLUMN recent_run_at DATETIME NULL")
    except Exception:
        pass

async def get_db():
    async with async_session_maker() as session:
        yield session
