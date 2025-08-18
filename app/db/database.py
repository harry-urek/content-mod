# app/database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

DATABASE_URL = "sqlite+aiosqlite:///./app/db/app.db"

# Async engine for SQLite
engine = create_async_engine(DATABASE_URL, echo=True, future=True)

# Session factory
async_session_maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

Base = declarative_base()


# Dependency for FastAPI routes
async def get_db():
    async with async_session_maker() as session:
        yield session
