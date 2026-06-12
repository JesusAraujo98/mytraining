"""Store de sesiones en Redis.

Layout: una key por sesión con TTL = vida del refresh token.

    session:{session_id}  →  hash { user_id, refresh_hash }

Rotación de refresh tokens: cada /refresh invalida el token anterior y
emite uno nuevo. Si llega un refresh token viejo (posible robo), la
sesión completa se revoca — eso es detección de replay, no solo rotación.
"""

from dataclasses import dataclass

from redis.asyncio import Redis

from app import security


@dataclass
class SessionTokens:
    session_id: str
    refresh_token: str


def _key(session_id: str) -> str:
    return f"session:{session_id}"


async def create_session(
    redis: Redis, *, user_id: str, ttl_seconds: int
) -> SessionTokens:
    session_id = security.new_session_id()
    refresh_token = security.new_refresh_token()
    await redis.hset(
        _key(session_id),
        mapping={
            "user_id": user_id,
            "refresh_hash": security.hash_refresh_token(refresh_token),
        },
    )
    await redis.expire(_key(session_id), ttl_seconds)
    return SessionTokens(session_id=session_id, refresh_token=refresh_token)


async def rotate_refresh_token(
    redis: Redis, *, session_id: str, presented_token: str, ttl_seconds: int
) -> SessionTokens | None:
    """Devuelve nuevos tokens, o None si la sesión no existe / token inválido."""
    data = await redis.hgetall(_key(session_id))
    if not data:
        return None
    if data["refresh_hash"] != security.hash_refresh_token(presented_token):
        # Replay de un token ya rotado → revocamos la sesión entera
        await redis.delete(_key(session_id))
        return None

    new_token = security.new_refresh_token()
    await redis.hset(
        _key(session_id), "refresh_hash", security.hash_refresh_token(new_token)
    )
    await redis.expire(_key(session_id), ttl_seconds)
    return SessionTokens(session_id=session_id, refresh_token=new_token)


async def get_session_user(redis: Redis, *, session_id: str) -> str | None:
    return await redis.hget(_key(session_id), "user_id")


async def revoke_session(redis: Redis, *, session_id: str) -> None:
    await redis.delete(_key(session_id))
