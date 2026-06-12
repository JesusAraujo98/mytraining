# auth-service

Identidad de Pilón: JWT + refresh tokens con rotación, MFA TOTP,
sesiones en Redis.

## Endpoints

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/v1/auth/register` | — | Crea usuario (email + password ≥10 chars) |
| POST | `/v1/auth/login` | — | Devuelve access + refresh token. Si el usuario tiene MFA, requiere `totp_code` |
| POST | `/v1/auth/refresh` | — | Rota el refresh token. Replay de un token viejo revoca la sesión |
| POST | `/v1/auth/logout` | Bearer | Revoca la sesión en Redis |
| GET | `/v1/auth/me` | Bearer | Perfil del usuario autenticado |
| POST | `/v1/auth/mfa/enroll` | Bearer | Genera secret TOTP (devuelve otpauth URI para el QR) |
| POST | `/v1/auth/mfa/activate` | Bearer | Confirma un código y activa MFA |
| GET | `/health/live` | — | Liveness probe |
| GET | `/health/ready` | — | Readiness probe (PostgreSQL + Redis) |

## Correr local

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql+asyncpg://pilon:pilon@localhost:5432/auth
export REDIS_URL=redis://localhost:6379/0
export JWT_SECRET=$(openssl rand -base64 48)
export TOTP_ENCRYPTION_KEY=$(python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())")

alembic upgrade head
uvicorn app.main:app --port 8080
```

## Tests

```bash
python -m unittest discover -s tests -v
```

## Decisiones de diseño

- **Refresh tokens opacos, no JWT:** en Redis solo vive su hash SHA-256.
  Revocables al instante; un dump de Redis no sirve para autenticarse.
- **JWT corto (15 min) + sesión en Redis:** el middleware valida firma *y*
  que la sesión exista — logout es inmediato, no "esperar a que expire".
- **TOTP secret cifrado (Fernet)** con key separada del `JWT_SECRET`:
  comprometer la DB no compromete el segundo factor.
- **Argon2** para passwords (memory-hard, resistente a GPU cracking).
