import hashlib
import hmac
import secrets
from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession
from .database import get_db
from .models import User

PASSWORD_ITERATIONS = 600_000

def hash_api_key(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()

def new_api_key() -> tuple[str, str]:
    raw = secrets.token_urlsafe(32)
    return raw, hash_api_key(raw)

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), PASSWORD_ITERATIONS).hex()
    return f"pbkdf2_sha256${PASSWORD_ITERATIONS}${salt}${digest}"

def verify_password(password: str, encoded: str | None) -> bool:
    if not encoded:
        return False
    try:
        _, iterations, salt, expected = encoded.split("$", 3)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations)).hex()
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False

def get_current_user(x_api_key: str = Header(default=""), db: DBSession = Depends(get_db)) -> User:
    if not x_api_key:
        raise HTTPException(401, "Authentication is required.")
    user = db.scalar(select(User).where(User.api_key_hash == hash_api_key(x_api_key)))
    if not user:
        raise HTTPException(401, "The session credential is invalid or expired.")
    return user
