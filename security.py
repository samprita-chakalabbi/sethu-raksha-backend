import hashlib
from datetime import timedelta
import bcrypt
from jose import jwt, JWTError
from .config import settings
from .common import utcnow


def hash_password(pw: str) -> str:
    return bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(pw.encode(), hashed.encode())
    except ValueError:
        return False


def create_token(email: str, role: str) -> str:
    exp = utcnow() + timedelta(minutes=settings.TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": email, "role": role, "exp": exp}, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str):
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except JWTError:
        return None


def hash_account(alias: str) -> str:
    """Synthetic accounts only ever appear as salted hashes."""
    digest = hashlib.sha256(f"{settings.ACCOUNT_HASH_SALT}:{alias}".encode()).hexdigest()
    return "AC-" + digest[:10].upper()
