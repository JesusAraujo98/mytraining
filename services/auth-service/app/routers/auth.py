import uuid

import jwt as pyjwt
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas, security, sessions
from app.config import Settings, get_settings
from app.db import get_db
from app.models import User
from app.telemetry import get_tracer

router = APIRouter(prefix="/v1/auth", tags=["auth"])
bearer = HTTPBearer(auto_error=False)

# Mensaje único para email inexistente, password mal y TOTP mal:
# no le confirmamos a un atacante cuáles cuentas existen.
INVALID_CREDENTIALS = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED, detail="credenciales inválidas"
)


async def current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> tuple[User, str]:
    """Valida el JWT y que la sesión siga viva en Redis (revocable)."""
    if credentials is None:
        raise INVALID_CREDENTIALS
    try:
        payload = security.decode_access_token(
            credentials.credentials,
            secret=settings.jwt_secret,
            issuer=settings.jwt_issuer,
        )
    except pyjwt.InvalidTokenError:
        raise INVALID_CREDENTIALS from None

    session_user = await sessions.get_session_user(
        request.app.state.redis, session_id=payload["sid"]
    )
    if session_user != payload["sub"]:
        raise INVALID_CREDENTIALS

    user = await db.get(User, uuid.UUID(payload["sub"]))
    if user is None:
        raise INVALID_CREDENTIALS
    return user, payload["sid"]


async def _issue_tokens(
    request: Request, user: User, settings: Settings
) -> schemas.TokenResponse:
    session = await sessions.create_session(
        request.app.state.redis,
        user_id=str(user.id),
        ttl_seconds=settings.refresh_token_ttl_seconds,
    )
    access = security.create_access_token(
        user_id=str(user.id),
        session_id=session.session_id,
        secret=settings.jwt_secret,
        issuer=settings.jwt_issuer,
        ttl_seconds=settings.access_token_ttl_seconds,
    )
    return schemas.TokenResponse(
        access_token=access,
        refresh_token=session.refresh_token,
        session_id=session.session_id,
        expires_in=settings.access_token_ttl_seconds,
    )


@router.post(
    "/register",
    response_model=schemas.UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    body: schemas.RegisterRequest,
    db: AsyncSession = Depends(get_db),
) -> schemas.UserResponse:
    with get_tracer().start_as_current_span("auth.register"):
        existing = await db.scalar(select(User).where(User.email == body.email))
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT, detail="email ya registrado"
            )
        user = User(
            email=body.email,
            password_hash=security.hash_password(body.password),
        )
        db.add(user)
        await db.commit()
        return schemas.UserResponse(
            id=str(user.id), email=user.email, mfa_enabled=user.mfa_enabled
        )


@router.post("/login", response_model=schemas.TokenResponse)
async def login(
    body: schemas.LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> schemas.TokenResponse:
    with get_tracer().start_as_current_span("auth.login"):
        user = await db.scalar(select(User).where(User.email == body.email))
        if user is None or not security.verify_password(
            body.password, user.password_hash
        ):
            raise INVALID_CREDENTIALS

        if user.mfa_enabled:
            if body.totp_code is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="totp_code requerido",
                )
            secret = security.decrypt_totp_secret(
                user.totp_secret_enc, encryption_key=settings.totp_encryption_key
            )
            if not security.verify_totp(secret, body.totp_code):
                raise INVALID_CREDENTIALS

        return await _issue_tokens(request, user, settings)


@router.post("/refresh", response_model=schemas.TokenResponse)
async def refresh(
    body: schemas.RefreshRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
) -> schemas.TokenResponse:
    with get_tracer().start_as_current_span("auth.refresh"):
        rotated = await sessions.rotate_refresh_token(
            request.app.state.redis,
            session_id=body.session_id,
            presented_token=body.refresh_token,
            ttl_seconds=settings.refresh_token_ttl_seconds,
        )
        if rotated is None:
            raise INVALID_CREDENTIALS

        user_id = await sessions.get_session_user(
            request.app.state.redis, session_id=rotated.session_id
        )
        access = security.create_access_token(
            user_id=user_id,
            session_id=rotated.session_id,
            secret=settings.jwt_secret,
            issuer=settings.jwt_issuer,
            ttl_seconds=settings.access_token_ttl_seconds,
        )
        return schemas.TokenResponse(
            access_token=access,
            refresh_token=rotated.refresh_token,
            session_id=rotated.session_id,
            expires_in=settings.access_token_ttl_seconds,
        )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    user_session: tuple[User, str] = Depends(current_user),
) -> None:
    _, session_id = user_session
    await sessions.revoke_session(request.app.state.redis, session_id=session_id)


@router.get("/me", response_model=schemas.UserResponse)
async def me(
    user_session: tuple[User, str] = Depends(current_user),
) -> schemas.UserResponse:
    user, _ = user_session
    return schemas.UserResponse(
        id=str(user.id), email=user.email, mfa_enabled=user.mfa_enabled
    )


@router.post("/mfa/enroll", response_model=schemas.MfaEnrollResponse)
async def mfa_enroll(
    user_session: tuple[User, str] = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> schemas.MfaEnrollResponse:
    """Genera el secret y lo guarda cifrado, pero mfa_enabled sigue en false
    hasta que /mfa/activate confirme que el usuario configuró su app TOTP."""
    user, _ = user_session
    secret = security.generate_totp_secret()
    user.totp_secret_enc = security.encrypt_totp_secret(
        secret, encryption_key=settings.totp_encryption_key
    )
    user.mfa_enabled = False
    db.add(user)
    await db.commit()
    return schemas.MfaEnrollResponse(
        secret=secret,
        otpauth_uri=security.totp_provisioning_uri(secret, email=user.email),
    )


@router.post("/mfa/activate", response_model=schemas.UserResponse)
async def mfa_activate(
    body: schemas.MfaActivateRequest,
    user_session: tuple[User, str] = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> schemas.UserResponse:
    user, _ = user_session
    if user.totp_secret_enc is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="primero llama /mfa/enroll",
        )
    secret = security.decrypt_totp_secret(
        user.totp_secret_enc, encryption_key=settings.totp_encryption_key
    )
    if not security.verify_totp(secret, body.totp_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="código TOTP inválido"
        )
    user.mfa_enabled = True
    db.add(user)
    await db.commit()
    return schemas.UserResponse(
        id=str(user.id), email=user.email, mfa_enabled=user.mfa_enabled
    )
