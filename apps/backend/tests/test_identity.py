import pytest
from httpx import AsyncClient

# Mark all tests in this file as async
pytestmark = pytest.mark.asyncio

# ==========================================
# REGISTRATION & LOGIN (Core Flows)
# ==========================================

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
    assert "password" not in data

async def test_register_duplicate_email(async_client: AsyncClient):
    """Ensure the system rejects duplicate email addresses."""
    user_payload = {
        "email": "duplicate@example.com",
        "password": "strongpassword123",
        "full_name": "First User"
    }
    
    await async_client.post("/api/v1/auth/register", json=user_payload)
    response = await async_client.post("/api/v1/auth/register", json=user_payload)
    
    assert response.status_code == 400
    assert "already registered" in response.json()["message"].lower() or "exists" in response.json()["message"].lower()

async def test_user_login_success(async_client: AsyncClient):
    """Test login to receive a valid JWT."""
    await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "login_test@example.com",
            "password": "loginpassword123",
            "full_name": "Login User"
        }
    )
    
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
    assert "refresh_token" in data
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
    assert response.json()["message"] == "Invalid email or password."


# ==========================================
# INPUT VALIDATION (Pydantic Layer)
# ==========================================

async def test_register_invalid_email_format(async_client: AsyncClient):
    """Ensure Pydantic catches malformed emails before hitting the service."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "not-an-email-address",
            "password": "strongpassword123",
            "full_name": "Bad Email User"
        }
    )
    
    assert response.status_code == 422  # FastAPI's default validation error code
    assert "email" in response.text.lower()

async def test_register_missing_fields(async_client: AsyncClient):
    """Ensure required fields are enforced."""
    response = await async_client.post(
        "/api/v1/auth/register",
        json={
            "email": "missingpass@example.com",
            "full_name": "Missing Pass"
            # password intentionally omitted
        }
    )
    
    assert response.status_code == 422


# ==========================================
# REFRESH TOKEN FLOWS
# ==========================================

async def test_refresh_token_success(async_client: AsyncClient):
    """Test successfully exchanging a valid refresh token for new tokens."""
    # 1. Register & Login to get a real refresh token
    await async_client.post(
        "/api/v1/auth/register",
        json={"email": "refresh@example.com", "password": "password123", "full_name": "Refresh User"}
    )
    login_resp = await async_client.post(
        "/api/v1/auth/login",
        data={"username": "refresh@example.com", "password": "password123"}
    )
    
    refresh_token = login_resp.json()["refresh_token"]
    old_access_token = login_resp.json()["access_token"]

    # 2. Hit the refresh endpoint (assuming POST with JSON body based on common patterns)
    refresh_resp = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    
    assert refresh_resp.status_code == 200
    data = refresh_resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["access_token"] != old_access_token
    assert data["refresh_token"] != refresh_token  # Should issue a rotated refresh token

async def test_refresh_token_invalid(async_client: AsyncClient):
    """Ensure system rejects fabricated refresh tokens."""
    response = await async_client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": "fabricate_invalid_token_string_here"}
    )
    
    assert response.status_code == 401
    assert "invalid refresh token" in response.json()["message"].lower()


# ==========================================
# OAUTH LOGIN FLOWS
# ==========================================

async def test_oauth_login_new_user(async_client: AsyncClient):
    """Test OAuth login for a completely new user."""
    response = await async_client.post(
        "/api/v1/auth/oauth/login",
        json={
            "provider": "google",
            "id_token": "mock_jwt_id_token_string"
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data