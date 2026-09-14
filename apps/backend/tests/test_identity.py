import pytest
from httpx import AsyncClient

# Mark all tests in this file as async so we don't have to decorate every single one
pytestmark = pytest.mark.asyncio

async def test_register_new_user(async_client: AsyncClient):
    """Test successful user registration."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "testuser@example.com",
            "password": "strongpassword123",
            "full_name": "Test User"
        }
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "testuser@example.com"
    assert "id" in data
    assert "password" not in data  # Ensure we never leak the password hash

async def test_register_duplicate_email(async_client: AsyncClient):
    """Ensure the system rejects duplicate email addresses."""
    user_payload = {
        "email": "duplicate@example.com",
        "password": "strongpassword123",
        "full_name": "First User"
    }
    
    # First registration should succeed
    await async_client.post("/api/v1/auth/register", json=user_payload)
    
    # Second registration with the same email should fail
    response = await async_client.post("/api/v1/auth/register", json=user_payload)
    
    assert response.status_code == 400
    # Updated: Checking 'message' instead of 'detail'
    assert "already registered" in response.json()["message"].lower() or "exists" in response.json()["message"].lower()

async def test_user_login_success(async_client: AsyncClient):
    """Test login to receive a valid JWT."""
    # Register the user first
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "login_test@example.com",
            "password": "loginpassword123",
            "full_name": "Login User"
        }
    )
    
    # FastAPI's OAuth2PasswordRequestForm expects form data, not JSON
    response = await async_client.post(
        "/api/v1/auth/login",
        data={
            "username": "login_test@example.com",
            "password": "loginpassword123"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

async def test_user_login_invalid_credentials(async_client: AsyncClient):
    """Test login failure with wrong password."""
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "wrongpass@example.com",
            "password": "correctpassword",
            "full_name": "Wrong Pass User"
        }
    )
    
    response = await async_client.post(
        "/api/v1/auth/login",
        data={
            "username": "wrongpass@example.com",
            "password": "wrongpassword"
        }
    )
    
    assert response.status_code == 401
    # Updated: Checking 'message' and matching your exact service error string
    assert response.json()["message"] == "Invalid email or password."