from datetime import datetime
from uuid import UUID
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.identity.models import User, RefreshToken, OAuthAccount

class IdentityRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    # --- User Operations ---

    async def count_all(self) -> int:
        stmt = select(func.count()).select_from(User)
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def get_user_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
    
    async def get_user_by_id(self, user_id: int) -> User | None:
        stmt = select(User).where(User.id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_user(self, email: str, password_hash: str | None, role: str = "normal_user") -> User:
        new_user = User(
            email=email, 
            password_hash=password_hash, 
            role=role
        )
        self.session.add(new_user)
        await self.session.flush()
        return new_user

    # --- Refresh Token Operations (ADR-013) ---

    async def get_refresh_token(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token == token_hash)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_refresh_token(
        self, 
        user_id: int, 
        token_hash: str, 
        family_id: UUID, 
        expires_at: datetime, 
        ip_address: str | None = None, 
        user_agent: str | None = None
    ) -> RefreshToken:
        new_token = RefreshToken(
            user_id=user_id,
            token=token_hash,
            family_id=family_id,
            expires_at=expires_at,
            ip_address=ip_address,
            user_agent=user_agent
        )
        self.session.add(new_token)
        await self.session.flush()
        return new_token

    async def revoke_token_family(self, family_id: UUID) -> None:
        """
        Executes ADR-013: Cascading Revocation.
        Instantly invalidates the entire chain of tokens to lock out attackers.
        """
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id)
            .values(is_revoked=True)
        )
        await self.session.execute(stmt)
        await self.session.flush()

    async def get_user_by_oauth(self, provider: str, provider_account_id: str) -> User | None:
        """Finds a user based on their Google/Apple ID."""
        stmt = (
            select(User)
            .join(OAuthAccount, User.id == OAuthAccount.user_id)
            .where(
                OAuthAccount.provider == provider,
                OAuthAccount.provider_account_id == provider_account_id
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def link_oauth_account(self, user_id: int, provider: str, provider_account_id: str) -> OAuthAccount:
        """Links a Google/Apple account to an existing user."""
        new_oauth = OAuthAccount(
            user_id=user_id,
            provider=provider,
            provider_account_id=provider_account_id
        )
        self.session.add(new_oauth)
        await self.session.flush()
        return new_oauth