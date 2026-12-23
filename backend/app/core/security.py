import hashlib
import hmac
import secrets
from datetime import datetime, timedelta

import jwt
from pwdlib import PasswordHash

SESSION_HOURS = 2
# No letters or digits that look alike, because people read these codes aloud.
CODE_LETTERS = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"

_hasher = PasswordHash.recommended()
# Checked when the email is unknown, so a wrong email takes as long as a wrong password.
_NO_USER_HASH = _hasher.hash(secrets.token_hex(16))


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def password_matches(password: str, stored: str | None) -> bool:
    return _hasher.verify(password, stored or _NO_USER_HASH) and stored is not None


def make_session(user_id: str, secret: str, at: datetime) -> str:
    claims = {"sub": user_id, "iat": at, "exp": at + timedelta(hours=SESSION_HOURS)}
    return jwt.encode(claims, secret, algorithm="HS256")


def read_session(token: str, secret: str) -> str | None:
    try:
        claims = jwt.decode(
            token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
        )
    except jwt.InvalidTokenError:
        return None
    return claims["sub"]


def new_token() -> str:
    return secrets.token_urlsafe(24)


def new_code(length: int = 8) -> str:
    return "".join(secrets.choice(CODE_LETTERS) for _ in range(length))


def hash_token(token: str) -> str:
    """For random tokens and codes only. Passwords need the slow hash above."""
    return hashlib.sha256(token.strip().encode()).hexdigest()


def sign_zone(zone_id: str, secret: str) -> str:
    mark = hmac.new(secret.encode(), f"zone:{zone_id}".encode(), hashlib.sha256).hexdigest()
    return f"{zone_id}.{mark[:32]}"


def read_zone_token(token: str, secret: str) -> str | None:
    zone_id = token.rpartition(".")[0]
    return (
        zone_id
        if hmac.compare_digest(token.encode(), sign_zone(zone_id, secret).encode())
        else None
    )
