import asyncio
import sys
from pathlib import Path

# Add the project root to sys.path so 'from src...' imports work correctly at runtime
project_root = Path(__file__).resolve().parent.parent.parent
sys.path.append(str(project_root))

from sqlalchemy import select
from src.core.config import settings
from src.core.security import get_password_hash
from src.identity.models import User
from src.database.base import AsyncSessionLocal # <--- Updated to match your base.py


async def seed_super_admin():
    email = settings.FIRST_SUPERUSER_EMAIL
    password = settings.FIRST_SUPERUSER_PASSWORD
    
    print(f"[*] Starting database seed process...")
    print(f"[*] Checking for existing super admin: {email}")

    # Use your AsyncSessionLocal from base.py
    async with AsyncSessionLocal() as session:
        # 1. Check if the user already exists
        query = select(User).where(User.email == email)
        result = await session.execute(query)
        existing_user = result.scalars().first()

        if existing_user:
            print(f"[!] User '{email}' already exists. Skipping creation.")
            return

        # 2. Hash the password and create the user
        print(f"[*] Hashing password and creating user...")
        hashed_password = get_password_hash(password)
        
        super_admin = User(
            email=email,
            password_hash=hashed_password,
            role="super_admin"
        )

        # 3. Add to session and commit
        session.add(super_admin)
        await session.commit()
        
        print(f"[SUCCESS] Super admin '{email}' successfully seeded into the database!")

if __name__ == "__main__":
    asyncio.run(seed_super_admin())