import os
import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.pool import NullPool
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ENV_PATH = os.path.join(BASE_DIR, ".env.test")
load_dotenv(ENV_PATH)

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise ValueError(f"TEST_DATABASE_URL is not set. Could not find or load {ENV_PATH}")

from src.main import app
from src.database.base import Base, get_db

# Engine and SessionMaker
engine = create_async_engine(TEST_DATABASE_URL, echo=False, poolclass=NullPool)
TestingSessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 3. Database Table Lifecycle
@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_database():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    yield
    
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

# 3.5 Clear Data Between Tests
@pytest_asyncio.fixture(scope="function", autouse=True)
async def clear_database_between_tests():
    """Wipes the database tables before each test to prevent state pollution."""
    async with engine.begin() as conn:
        # Dynamically grab all table names from SQLAlchemy, excluding internal PostGIS tables
        tables = ", ".join(
            table.name for table in Base.metadata.sorted_tables if table.name != "spatial_ref_sys"
        )
        if tables:
            # TRUNCATE is much faster than DROP/CREATE and RESTART IDENTITY resets the ID counters to 1
            await conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE;"))

# 4. Safe Database Session (no 'async with' to avoid teardown conflicts)
@pytest_asyncio.fixture(scope="function")
async def db_session():
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        await session.close()

# 5. Async Test Client
@pytest_asyncio.fixture(scope="function")
async def async_client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client

    app.dependency_overrides.clear()