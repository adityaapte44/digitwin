from datetime import datetime, timedelta, timezone

import bcrypt
from jose import JWTError, jwt

from digitwin.config import get_settings

# passlib's CryptContext is unmaintained and incompatible with bcrypt>=4.1
# (it probes bcrypt.__about__.__version__, which bcrypt 4.1 removed) — call
# the bcrypt library directly instead.
_BCRYPT_MAX_BYTES = 72  # bcrypt silently ignores bytes beyond this; truncate deliberately


def hash_password(password: str) -> str:
    truncated = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.hashpw(truncated, bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed: str) -> bool:
    truncated = password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
    return bcrypt.checkpw(truncated, hashed.encode("utf-8"))


def create_access_token(subject: str) -> str:
    settings = get_settings()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str | None:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return payload.get("sub")
    except JWTError:
        return None
