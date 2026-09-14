from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
import uuid
import bcrypt
from jose import jwt, JWTError
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from src.core.config import settings
from src.core.exceptions import Unauthorized, PermissionDenied

# 1. Token Extractor
oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

# 2. Password Cryptography (Native bcrypt)
def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode('utf-8'), 
        hashed_password.encode('utf-8')
    )

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

# 3. JWT Lifecycle Engine
def create_access_token(subject: str | int, role: str) -> str:
    """Generates a JWT valid for the configured expiration time."""
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "exp": expire,
        "iat": now,                     # Issued at time
        "jti": str(uuid.uuid4()),       # Guarantees token uniqueness
        "sub": str(subject), 
        "role": role
    }
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.SECRET_KEY.get_secret_value(),
        algorithm=settings.ALGORITHM
    )
    return encoded_jwt

# 4. Identity Resolver
def get_current_token_payload(token: str = Depends(oauth2_scheme)) -> Dict[str, Any]:
    """
    Decodes the JWT to extract user information.
    Throws our custom domain exception if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(token, settings.SECRET_KEY.get_secret_value(), algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        role = payload.get("role")
        
        if user_id is None or role is None:
            raise Unauthorized(message="Token is missing required payload claims.")
            
        return {"user_id": str(user_id), "role": str(role)}
        
    except JWTError:
        raise Unauthorized(message="Could not validate credentials or token has expired.")

# 5. Role-Based Access Control
class RoleChecker:
    """
    FastAPI Dependency to enforce endpoint-level permissions.
    Usage: @router.get("/admin", dependencies=[Depends(RoleChecker(["super_admin"]))])
    """
    def __init__(self, allowed_roles: List[str]):
        self.allowed_roles = allowed_roles

    def __call__(self, token_payload: Dict[str, Any] = Depends(get_current_token_payload)) -> Dict[str, Any]:
        if token_payload.get("role") not in self.allowed_roles:
            raise PermissionDenied(
                message="You do not have the required permissions to access this resource."
            )
        return token_payload