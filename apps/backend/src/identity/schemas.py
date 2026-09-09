from datetime import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict

# --- User Schemas ---

class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str = Field(
        ...,
        min_length=8, 
        max_length=72, # Enforces the bcrypt limit
        description="Password must be between 8 and 72 characters"
    )

class UserResponse(UserBase):
    id: int
    role: str
    created_at: datetime
    updated_at: datetime

    # Tells Pydantic to read data even if it is not a dict (e.g., an SQLAlchemy model)
    model_config = ConfigDict(from_attributes=True)

# --- Token Schemas ---

class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenRefreshRequest(BaseModel):
    refresh_token: str

# --- OAuth Schemas ---

class OAuthLogin(BaseModel):
    provider: str = Field(..., description="Must be 'google' or 'apple'")
    id_token: str = Field(..., description="The identity token provided by Google/Apple client SDK")