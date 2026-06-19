"""
Authentication API — register, login, JWT token management.
"""
import hashlib
import os
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from jose import jwt, JWTError

from app.config import settings
from app.db.sqlite import get_db
from app.models.user import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


def hash_password(password: str) -> str:
    """Hash password with PBKDF2-SHA256 (built-in, no deps needed)."""
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 100000)
    return salt.hex() + ":" + key.hex()


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a password against its PBKDF2 hash."""
    try:
        salt_hex, key_hex = hashed.split(":")
        salt = bytes.fromhex(salt_hex)
        key = bytes.fromhex(key_hex)
        new_key = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, 100000)
        return new_key == key
    except (ValueError, AttributeError):
        return False


def create_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None


def get_current_user_id(authorization: str = Header(default="")) -> str:
    """FastAPI dependency: extract user_id from Bearer token."""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录，请先登录")
    token = authorization[7:]
    user_id = decode_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="登录已过期，请重新登录")
    return user_id


# ── Endpoints ──

@router.post("/register")
def register(body: dict, db: Session = Depends(get_db)):
    """Register a new user account."""
    username = (body.get("username") or "").strip()
    email = (body.get("email") or "").strip().lower()
    password = (body.get("password") or "").strip()

    if not username or not email or not password:
        raise HTTPException(status_code=400, detail="用户名、邮箱、密码不能为空")
    if len(password) < 6:
        raise HTTPException(status_code=400, detail="密码长度至少 6 位")

    # Check duplicates
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="该邮箱已被注册")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="该用户名已被使用")

    user = User(
        username=username,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_token(user.id)
    return {
        "token": token,
        "user": {"id": user.id, "username": user.username, "email": user.email},
    }


@router.post("/login")
def login(body: dict, db: Session = Depends(get_db)):
    """Login and return a JWT token."""
    email = (body.get("email") or "").strip().lower()
    password = (body.get("password") or "").strip()

    if not email or not password:
        raise HTTPException(status_code=400, detail="邮箱和密码不能为空")

    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(password, user.password_hash):
        raise HTTPException(status_code=401, detail="邮箱或密码错误")

    token = create_token(user.id)
    return {
        "token": token,
        "user": {"id": user.id, "username": user.username, "email": user.email},
    }
