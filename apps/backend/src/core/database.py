from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine


from src.core.config import settings

# 1. The Async Engine
# Configured with production-ready connection pooling parameters
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=20,          # Base number of connections kept alive
    max_overflow=10,       # Allow 10 extra temporary connections during traffic spikes
    pool_timeout=30,       # Wait up to 30 seconds for a free connection before throwing an error
    pool_pre_ping=True,    # Verify connection health before checking it out of the pool
    echo=False             # Set to True if you want to print raw SQL to the console for debugging
)

# 2. The Session Factory
# expire_on_commit=False is critical for async SQLAlchemy to prevent DetachedInstanceErrors
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# 3. The FastAPI Dependency
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Yields an async database session for FastAPI routes.
    The context manager ensures the connection is safely returned 
    to the pool after the HTTP request finishes.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()