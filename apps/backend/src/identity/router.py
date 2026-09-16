from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, Dict

from src.database.base import get_db
from src.identity.repository import IdentityRepository
from src.identity.service import IdentityService
from src.identity.schemas import (
    UserCreate, 
    UserResponse, 
    TokenResponse, 
    TokenRefreshRequest, 
    OAuthLogin
)
from src.core.security import get_current_token_payload

router = APIRouter(prefix="/auth", tags=["Authentication"])

def get_identity_service(session: AsyncSession = Depends(get_db)) -> IdentityService:
    """Dependency injection for the Identity service layer."""
    repo = IdentityRepository(session)
    return IdentityService(repo)

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_in: UserCreate,
    service: IdentityService = Depends(get_identity_service)
):
    """Register a new normal_user."""
    return await service.register_user(user_in)

@router.post("/login", response_model=TokenResponse)
async def login(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: IdentityService = Depends(get_identity_service)
):
    """
    Authenticate a user. 
    Uses OAuth2PasswordRequestForm to natively support the Swagger UI 'Authorize' button.
    """
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    return await service.login_user(
        email=form_data.username,  # OAuth2 spec uses 'username' for the identifier
        password=form_data.password,
        ip_address=ip_address,
        user_agent=user_agent
    )

@router.post("/refresh", response_model=TokenResponse)
async def refresh(
    request: Request,
    token_in: TokenRefreshRequest,
    service: IdentityService = Depends(get_identity_service)
):
    """Rotate the session using ADR-013 cascading revocation rules."""
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    return await service.refresh_session(
        raw_refresh_token=token_in.refresh_token,
        ip_address=ip_address,
        user_agent=user_agent
    )

@router.post("/oauth/login", response_model=TokenResponse)
async def oauth_login(
    request: Request,
    oauth_in: OAuthLogin,
    service: IdentityService = Depends(get_identity_service)
):
    """Handle Google/Apple SSO linkage and login."""
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")
    
    return await service.oauth_login(
        oauth_in=oauth_in,
        ip_address=ip_address,
        user_agent=user_agent
    )

@router.get("/me", response_model=UserResponse)
async def get_me(
    token_payload: Dict[str, Any] = Depends(get_current_token_payload),
    service: IdentityService = Depends(get_identity_service)
):
    """
    Get the profile of the currently logged-in user.
    Used by the frontend to hydrate the global auth state on page refresh.
    """
    # The JWT stores the subject as a string, but our database uses integers
    user_id = int(token_payload["user_id"])
    return await service.get_current_user_profile(user_id)