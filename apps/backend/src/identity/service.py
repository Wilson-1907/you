import hashlib
import secrets
import uuid
from sqlalchemy import select
from datetime import datetime, timedelta, timezone

from src.core.config import settings
from src.core.security import get_password_hash, verify_password, create_access_token
from src.core.exceptions import BadRequest, Unauthorized
from src.identity.repository import IdentityRepository
from src.identity.schemas import UserCreate, TokenResponse, OAuthLogin
from src.identity.models import User


def _hash_token(token: str) -> str:
    """Helper to one-way hash refresh tokens before database storage."""
    return hashlib.sha256(token.encode()).hexdigest()


class IdentityService:
    def __init__(self, repository: IdentityRepository):
        self.repo = repository

    async def get_total_users_count(self) -> int:
        """Internal metric aggregation method. Orchestrated by Dashboard domain."""
        return await self.repo.count_all()

    async def register_user(self, user_in: UserCreate) -> User:
        existing_user = await self.repo.get_user_by_email(user_in.email)
        if existing_user:
            raise BadRequest(message="User with this email already exists.")
        
        hashed_pw = get_password_hash(user_in.password)
        return await self.repo.create_user(
            email=user_in.email, 
            password_hash=hashed_pw
        )

    async def login_user(self, email: str, password: str, ip_address: str | None = None, user_agent: str | None = None) -> TokenResponse:
        user = await self.repo.get_user_by_email(email)
        
        # Identical error messages prevent email enumeration attacks
        if not user or not user.password_hash or not verify_password(password, user.password_hash):
            raise Unauthorized(message="Invalid email or password.")
        
        return await self._generate_tokens(user.id, user.role, ip_address, user_agent)

    async def refresh_session(self, raw_refresh_token: str, ip_address: str | None = None, user_agent: str | None = None) -> TokenResponse:
        token_hash = _hash_token(raw_refresh_token)
        token_record = await self.repo.get_refresh_token(token_hash)

        if not token_record:
            raise Unauthorized(message="Invalid refresh token.")

        # ADR-013: The Trap - Token theft detection
        if token_record.is_revoked:
            await self.repo.revoke_token_family(token_record.family_id)
            raise Unauthorized(message="Security alert: Compromised token detected. Session terminated.")

        # Ensure timezone-aware datetime comparison
        if token_record.expires_at < datetime.now(timezone.utc):
            raise Unauthorized(message="Refresh token expired.")

        # Mark current token as spent
        token_record.is_revoked = True
        
        # Fetch the current role securely using SQLAlchemy's select construct
        stmt = await self.repo.session.execute(
            select(User.role).where(User.id == token_record.user_id)
        )
        current_role = stmt.scalar() or "normal_user"

        return await self._generate_tokens(
            user_id=token_record.user_id, 
            role=current_role,
            ip_address=ip_address, 
            user_agent=user_agent, 
            family_id=token_record.family_id
        )

    async def oauth_login(self, oauth_in: OAuthLogin, ip_address: str | None = None, user_agent: str | None = None) -> TokenResponse:
        # TODO: Decode and verify oauth_in.id_token against provider JWKS endpoints.
        # Mocking external extraction for now:
        mock_email = "oauth_user@example.com"
        mock_provider_account_id = "mock_12345"

        user = await self.repo.get_user_by_oauth(oauth_in.provider, mock_provider_account_id)
        
        if not user:
            user = await self.repo.get_user_by_email(mock_email)
            if user:
                await self.repo.link_oauth_account(user.id, oauth_in.provider, mock_provider_account_id)
            else:
                user = await self.repo.create_user(email=mock_email, password_hash=None)
                await self.repo.link_oauth_account(user.id, oauth_in.provider, mock_provider_account_id)

        return await self._generate_tokens(user.id, user.role, ip_address, user_agent)

    async def _generate_tokens(
        self, 
        user_id: int, 
        role: str,
        ip_address: str | None = None, 
        user_agent: str | None = None, 
        family_id: uuid.UUID | None = None
    ) -> TokenResponse:
        
        access_token = create_access_token(subject=str(user_id), role=role)
        
        raw_refresh_token = secrets.token_urlsafe(64)
        refresh_token_hash = _hash_token(raw_refresh_token)
        
        if not family_id:
            family_id = uuid.uuid4()
            
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        
        await self.repo.create_refresh_token(
            user_id=user_id,
            token_hash=refresh_token_hash,
            family_id=family_id,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return TokenResponse(
            access_token=access_token,
            refresh_token=raw_refresh_token,
            token_type="bearer"
        )

    async def get_current_user_profile(self, user_id: int) -> User:
        user = await self.repo.get_user_by_id(user_id)
        if not user:
            raise Unauthorized(message="User account not found or has been disabled.")
        return user