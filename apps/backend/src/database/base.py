from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from src.core.config import settings

# Core connection pool
engine = create_async_engine(
    str(settings.DATABASE_URL.unicode_string()),
    echo=settings.ENVIRONMENT == "development",
    pool_pre_ping=True,  
    pool_size=20,        
    max_overflow=10      
)

# Temporary workspace for each request
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

# SQLAlchemy 2.0 Base
class Base(DeclarativeBase):
    pass

# FastAPI Dependency for routers
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            # If the route finishes without raising an error, commit the transaction to disk
            await session.commit()
        except Exception:
            # If any exception is raised (e.g., our custom BadRequest), roll it back
            await session.rollback()
            raise
        finally:
            await session.close()