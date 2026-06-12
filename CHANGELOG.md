# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/1.1.0/).
Este proyecto sigue [Semantic Versioning](https://semver.org/lang/es/).

## [Unreleased]

### Added
- `auth-service` v0.1.0 — primer servicio del stack Pilón:
  - Registro y login con JWT (HS256, access token 15 min).
  - Refresh tokens opacos con rotación y detección de replay
    (un refresh token robado y reusado revoca la sesión completa).
  - Sesiones en Redis, revocables server-side (logout real, no solo
    expiración del JWT).
  - MFA vía TOTP (enroll → activate); secrets TOTP cifrados con Fernet
    en PostgreSQL, nunca en claro.
  - Passwords con Argon2.
  - Health checks `/health/live` y `/health/ready` (readiness verifica
    PostgreSQL y Redis).
  - OpenTelemetry: instrumentación FastAPI + spans en register/login/refresh.
    Sin collector configurado el servicio arranca igual (Fase 3).
  - Migraciones Alembic (`0001_create_users`).
  - 14 unit tests (JWT, Argon2, refresh tokens, TOTP, cifrado Fernet).
- `infra-requirements.md` — primer contrato de infra para el SRE.
