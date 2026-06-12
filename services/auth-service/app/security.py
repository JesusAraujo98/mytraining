"""Primitivas de seguridad: hashing de passwords, JWT, refresh tokens y TOTP.

Funciones puras que reciben sus parámetros explícitamente (secret, TTL)
para que los unit tests no necesiten env vars ni servicios externos.
"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.fernet import Fernet

_ph = PasswordHasher()

ALGORITHM = "HS256"


# ── Passwords ────────────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    return _ph.hash(plain)


def verify_password(plain: str, password_hash: str) -> bool:
    try:
        return _ph.verify(password_hash, plain)
    except VerifyMismatchError:
        return False


# ── Access tokens (JWT) ──────────────────────────────────────────────────────

def create_access_token(
    *,
    user_id: str,
    session_id: str,
    secret: str,
    issuer: str,
    ttl_seconds: int,
) -> str:
    now = datetime.now(UTC)
    payload = {
        "iss": issuer,
        "sub": user_id,
        "sid": session_id,
        "iat": now,
        "exp": now + timedelta(seconds=ttl_seconds),
        "typ": "access",
    }
    return jwt.encode(payload, secret, algorithm=ALGORITHM)


def decode_access_token(token: str, *, secret: str, issuer: str) -> dict:
    """Lanza jwt.InvalidTokenError (o subclase) si el token no es válido."""
    payload = jwt.decode(
        token,
        secret,
        algorithms=[ALGORITHM],
        issuer=issuer,
        options={"require": ["exp", "iat", "sub", "sid"]},
    )
    if payload.get("typ") != "access":
        raise jwt.InvalidTokenError("token type inválido")
    return payload


# ── Refresh tokens ───────────────────────────────────────────────────────────
# Opacos (no JWT): el valor solo existe en el cliente; en Redis guardamos
# únicamente su hash SHA-256. Si Redis se filtra, los tokens no sirven.

def new_session_id() -> str:
    return str(uuid.uuid4())


def new_refresh_token() -> str:
    return secrets.token_urlsafe(48)


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


# ── TOTP (MFA) ───────────────────────────────────────────────────────────────

def generate_totp_secret() -> str:
    return pyotp.random_base32()


def encrypt_totp_secret(secret: str, *, encryption_key: str) -> str:
    return Fernet(encryption_key.encode()).encrypt(secret.encode()).decode()


def decrypt_totp_secret(encrypted: str, *, encryption_key: str) -> str:
    return Fernet(encryption_key.encode()).decrypt(encrypted.encode()).decode()


def totp_provisioning_uri(secret: str, *, email: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name="Pilón")


def verify_totp(secret: str, code: str) -> bool:
    # valid_window=1 tolera ±30s de drift entre el reloj del cliente y el pod
    return pyotp.TOTP(secret).verify(code, valid_window=1)
