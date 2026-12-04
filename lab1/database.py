import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base

# Берем адрес из переменной окружения. Если её нет (локальный запуск) - используем localhost
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://app:app@db:5432/app")

engine = create_async_engine(DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
Base = declarative_base()

# Зависимость для получения сессии БД в роутах
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

# Функция для создания таблиц при старте приложения
async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)