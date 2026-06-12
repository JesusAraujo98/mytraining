# infra-requirements.md — contrato Claude → Jesús

> Release: `auth-service` v0.1.0 (primer servicio del stack)
> Última actualización: 2026-06-12

## Environment variables requeridas

| Variable | Servicio | Descripción |
|---|---|---|
| `DATABASE_URL` | auth-service | PostgreSQL connection string, formato `postgresql+asyncpg://user:pass@host:5432/auth`. **Secret** |
| `REDIS_URL` | auth-service | Redis connection string, formato `redis://host:6379/0` (o `rediss://` con TLS en Fase 2). **Secret** |
| `JWT_SECRET` | auth-service | Secret HS256 para firmar JWTs. Genéralo con `openssl rand -base64 48`. **Secret** |
| `TOTP_ENCRYPTION_KEY` | auth-service | Key Fernet para cifrar secrets TOTP en la DB. Genéralo con `python3 -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`. **Secret** |
| `ACCESS_TOKEN_TTL_SECONDS` | auth-service | Opcional, default `900` (15 min) |
| `REFRESH_TOKEN_TTL_SECONDS` | auth-service | Opcional, default `2592000` (30 días) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | auth-service | Opcional. **Déjala sin definir en Fase 1** — sin collector el servicio arranca igual. La defines en Fase 3 |
| `LOG_LEVEL` | auth-service | Opcional, default `INFO` |

## Puertos expuestos

| Servicio | Puerto | Protocolo |
|---|---|---|
| auth-service | 8080 | HTTP |

Probes: liveness `GET /health/live`, readiness `GET /health/ready`
(readiness verifica PostgreSQL y Redis; devuelve 503 si alguno no responde).

## Dependencias nuevas (desde el release anterior)

Primer release — todo es nuevo:

- **PostgreSQL 15+** con una database llamada `auth`. Para Fase 1 basta el
  Azure Database for PostgreSQL Flexible Server más chico (B1ms, sin HA).
  El usuario de la app necesita `CONNECT` + DDL en la database `auth`
  (las migraciones crean tablas).
- **Redis 7** para sesiones y refresh tokens. ⚠️ El roadmap pone Azure Cache
  for Redis hasta Fase 2 — para Fase 1 es suficiente un Redis **in-cluster**
  (Deployment de 1 réplica con la imagen `redis:7-alpine`, sin persistencia;
  las sesiones son datos efímeros por diseño). En Fase 2 solo cambias
  `REDIS_URL` y matas ese Deployment.
- **Migraciones:** la misma imagen del servicio corre las migraciones con el
  comando `alembic upgrade head` (necesita `DATABASE_URL`). Córrelo como
  K8s Job o initContainer **antes** de que arranque el Deployment.

## Breaking changes

- Ninguno (primer release).

## Estimación de recursos por pod

| Servicio | CPU request | CPU limit | RAM request | RAM limit |
|---|---|---|---|---|
| auth-service | 100m | 500m | 128Mi | 256Mi |

Nota: el hashing Argon2 es CPU-bound a propósito — el limit de 500m absorbe
los bursts de login. Con 2 réplicas en tus nodos B2s sobra.

---

### Notas para el deploy (Fase 1)

Build y push de la imagen (sin Docker local, el build corre en Azure):

```bash
az acr build \
  --registry pilondevacr \
  --image auth-service:$(git rev-parse --short HEAD) \
  services/auth-service/
```

Tag = git SHA, nunca `latest` (lo vas a agradecer en Fase 4 con ArgoCD).

Los 4 secrets van en un K8s Secret creado a mano por ahora
(`kubectl create secret generic auth-service-secrets ...`) — en Fase 2
migran a Key Vault + CSI driver y este archivo se actualizará.
