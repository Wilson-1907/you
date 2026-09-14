import os
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from dotenv import load_dotenv

# Load the test environment BEFORE importing the app
load_dotenv(".env.test")

# Now it's safe to import app components
from src.main import app
from src.database.base import Base, get_db
from src.core.security import create_access_token

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
if not TEST_DATABASE_URL:
    raise ValueError("TEST_DATABASE_URL is not set. Did you create .env.test?")

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestingSessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_database():
    """
    Creates tables before the suite runs and drops them after.
    CRITICAL: The target database must already exist and have 
    'CREATE EXTENSION postgis;' and 'CREATE EXTENSION vector;' applied.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

@pytest_asyncio.fixture
async def db_session():
    """Provides a fresh, isolated database session for a single test."""
    async with TestingSessionLocal() as session:
        yield session

@pytest_asyncio.fixture
async def async_client(db_session):
    """
    Overrides the FastAPI database dependency to use the test session,
    and yields an async HTTP client for integration testing endpoints.
    """
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        yield client
        
    app.dependency_overrides.clear()

# ==========================================
# Reusable Authentication Fixtures
# ==========================================

@pytest.fixture
def super_admin_token():
    """Generates a valid JWT for a super_admin without hitting the DB."""
    return create_access_token(subject=1, role="super_admin")

@pytest.fixture
def normal_user_token():
    """Generates a valid JWT for a standard user."""
    return create_access_token(subject=2, role="user")

@pytest.fixture
def super_admin_headers(super_admin_token):
    return {"Authorization": f"Bearer {super_admin_token}"}

@pytest.fixture
def normal_user_headers(normal_user_token):
    return {"Authorization": f"Bearer {normal_user_token}"}