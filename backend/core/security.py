from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from ..database import get_db
from ..models import User
from ..settings import settings
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")
passwords = CryptContext(schemes=["bcrypt"], deprecated="auto")
def hash_password(password): return passwords.hash(password)
def verify_password(password, hashed): return passwords.verify(password, hashed)
def create_token(user_id): return jwt.encode({"sub": str(user_id), "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_minutes)}, settings.secret_key, algorithm=settings.algorithm)
def current_user(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    try: user = db.get(User, int(jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm]).get("sub")))
    except (JWTError, TypeError, ValueError): user = None
    if not user: raise HTTPException(401, "Invalid or expired access token")
    return user
