"""Локальный учебный финтех-API с JWT и RBAC."""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal

import jwt
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

app = FastAPI(title="Fintech JWT API", version="1.0.0")
SECRET = os.getenv("JWT_SECRET") or secrets.token_hex(32)
if len(SECRET.encode()) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 bytes")
ALGORITHM = "HS256"
ISSUER = "fintech-demo"
AUDIENCE = "fintech-api"
TOKEN_MINUTES = 15
ITERATIONS = 600_000
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/v1/token")


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)


class UserPublic(BaseModel):
    username: str
    role: Literal["client", "admin"]


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Position(BaseModel):
    symbol: str
    quantity: int


def make_user(username: str, role: Literal["client", "admin"], password: str):
    salt = secrets.token_bytes(16)
    return {
        "profile": UserPublic(username=username, role=role),
        "salt": salt,
        "password_hash": hash_password(password, salt),
    }


# Только демонстрационные аккаунты для локального запуска.
USERS = {
    "client": make_user("client", "client", "ClientDemo2026!"),
    "admin": make_user("admin", "admin", "AdminDemo2026!"),
}
DUMMY_SALT = secrets.token_bytes(16)
DUMMY_HASH = hash_password("not-a-real-password", DUMMY_SALT)
PORTFOLIOS = {
    "client": [Position(symbol="SBER", quantity=10),
               Position(symbol="GAZP", quantity=5)],
    "admin": [],
}


def unauthorized(detail: str = "Invalid or expired token"):
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def authenticate(username: str, password: str) -> UserPublic | None:
    record = USERS.get(username)
    salt = record["salt"] if record else DUMMY_SALT
    expected = record["password_hash"] if record else DUMMY_HASH
    valid = hmac.compare_digest(hash_password(password, salt), expected)
    return record["profile"] if record and valid else None


def create_token(username: str, lifetime: timedelta | None = None) -> str:
    now = datetime.now(timezone.utc)
    expiry = now + (lifetime if lifetime is not None
                    else timedelta(minutes=TOKEN_MINUTES))
    return jwt.encode({
        "sub": username, "iat": now, "exp": expiry,
        "iss": ISSUER, "aud": AUDIENCE,
    }, SECRET, algorithm=ALGORITHM)


def current_user(token: Annotated[str, Depends(oauth2)]) -> UserPublic:
    try:
        payload = jwt.decode(
            token, SECRET, algorithms=[ALGORITHM],
            issuer=ISSUER, audience=AUDIENCE,
            options={"require": ["sub", "iat", "exp", "iss", "aud"]},
        )
        record = USERS.get(payload["sub"])
        if not record:
            raise unauthorized()
        return record["profile"]
    except jwt.ExpiredSignatureError:
        raise unauthorized("Token expired")
    except jwt.InvalidTokenError:
        raise unauthorized()


def require_admin(user: Annotated[UserPublic, Depends(current_user)]) -> UserPublic:
    if user.role != "admin":
        raise HTTPException(403, "Administrator role required")
    return user


@app.get("/api/v1/health", tags=["Сервис"])
def health():
    return {"status": "ok"}


@app.post("/api/v1/token", response_model=Token, tags=["Аутентификация"])
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]):
    user = authenticate(form.username, form.password)
    if user is None:
        raise unauthorized("Incorrect username or password")
    return Token(access_token=create_token(user.username))


@app.get("/api/v1/me", response_model=UserPublic, tags=["Клиент"])
def me(user: Annotated[UserPublic, Depends(current_user)]):
    return user


@app.get("/api/v1/portfolio", response_model=list[Position], tags=["Клиент"])
def portfolio(user: Annotated[UserPublic, Depends(current_user)]):
    return PORTFOLIOS.get(user.username, [])


@app.get("/api/v1/admin/users", response_model=list[UserPublic], tags=["Администратор"])
def list_users(admin: Annotated[UserPublic, Depends(require_admin)]):
    return [record["profile"] for record in USERS.values()]

