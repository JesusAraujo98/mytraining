# Pilón — Product Context

> Este documento es el contexto permanente del producto.
> Pásaselo a Claude al inicio de cada sesión de desarrollo.
> Última actualización: 2026-06-10

---

## Qué es Pilón

Pilón es una app de micro-inversión automática para el mercado mexicano.
El nombre viene del "pilón" — la feria o cambio extra que te dan en México.
El concepto: cada compra que haces te genera centavos de más que se invierten
automáticamente sin que tengas que pensar en ello.

**Tagline:** *"El cambio que siempre pierdes, trabajando para ti."*

---

## Cómo funciona — flujo core

1. El usuario paga con su **tarjeta virtual Pilón** (Visa, generada vía Stripe Issuing)
   o escanea un **QR CODI** para pagar.
2. El sistema detecta el monto de la transacción y calcula el **redondeo** según
   la regla configurada por el usuario:
   - **Modo centavos:** redondea al peso siguiente (ej. $132.40 → $133.00, diff $0.60)
   - **Modo pesos:** redondea a los $10 siguientes (ej. $132 → $140, diff $8.00)
   - **Modo agresivo:** redondea a los $50 siguientes (ej. $132 → $150, diff $18.00)
3. El **roundup amount** se retiene en el wallet interno del usuario.
4. Cuando el wallet acumula ≥ $50 MXN, el **investment router** ejecuta
   automáticamente una compra de CETES (o el instrumento configurado).
5. El usuario ve en tiempo real su saldo invertido crecer con cada compra.

---

## Instrumentos de inversión soportados (sandbox)

| Instrumento | Rendimiento aprox | Riesgo | Implementación sandbox |
|---|---|---|---|
| CETES 28 días | ~10.5% anual | Mínimo | Banxico API pública (tasas reales) |
| CETES 91 días | ~10.8% anual | Mínimo | Banxico API pública |
| Fondo conservador | ~9% anual | Bajo | Simulado con tasas reales |
| S&P 500 ETF | Variable | Medio | Alpha Vantage API (sandbox) |

---

## Microservicios — bounded contexts

### Dominio: Payments (core, crítico)
- **`payment-service`** — procesa pagos QR CODI y autoriza cargos en tarjeta virtual.
  Implementa idempotency keys (UUID v4 por transacción), outbox pattern hacia el
  event bus. Nunca pierde una transacción aunque el pod muera a mitad.
- **`card-issuing-service`** — gestiona el ciclo de vida de tarjetas virtuales Visa
  vía Stripe Issuing. Genera, freezea, unfreezes, y establece límites por MCC
  (merchant category code). PAN nunca toca la DB en claro — solo tokens.
- **`roundup-engine`** — consumer del event bus. Recibe `TransactionCompleted`,
  calcula el roundup según regla del usuario, emite `RoundupCalculated` y acredita
  el wallet interno. Idempotente: si recibe el mismo evento dos veces, ignora el duplicado.

### Dominio: Investment (async, tolerante a fallos)
- **`investment-router`** — acumula roundups en wallet hasta threshold ($50 MXN),
  ejecuta compras en CETES/fondos. Circuit breaker ante fallos de APIs externas.
  Si Banxico está caído, acumula y reintenta con backoff exponencial.
- **`portfolio-service`** — read model del estado de inversiones. Calcula rendimientos,
  histórico, proyecciones. CQRS: solo lee, nunca escribe al estado de inversiones.

### Dominio: Identity & Accounts
- **`auth-service`** — JWT + refresh tokens, MFA vía TOTP. Sesiones en Redis.
- **`account-service`** — perfil de usuario, KYC básico, preferencias de redondeo,
  gestión del wallet interno.

### Dominio: Infra transversal
- **`notification-service`** — push notifications, email, SMS. Consumer del event bus.
- **`reconciliation-worker`** — CronJob nocturno (2am UTC-6). Valida que suma de
  roundups del día = suma de transferencias a inversión. Abre alert en Datadog
  si hay discrepancia > $0.01 MXN.
- **`api-gateway`** — routing, rate limiting (100 req/min por usuario), auth validation.

---

## Stack tecnológico de la app (decisión de Claude)

- **Runtime:** Python 3.12 (FastAPI) para todos los servicios
- **Event bus:** Azure Service Bus (topics + subscriptions)
- **Bases de datos:**
  - PostgreSQL 15 — accounts, payments, investment records
  - Redis 7 — sessions, idempotency keys, wallet cache, pub/sub
  - TimescaleDB — transaction history (series de tiempo)
- **Tarjetas:** Stripe Issuing (sandbox mode)
- **Pagos QR:** CODI (simulado en sandbox)
- **Market data:** Banxico API (tasas CETES reales) + Alpha Vantage (ETFs)
- **Containerización:** Docker, imágenes en Azure Container Registry

---

## Stack de infra (responsabilidad de Jesús — SRE)

- **Orquestación:** AKS (Azure Kubernetes Service)
- **IaC:** Terraform
- **GitOps:** ArgoCD
- **CI/CD:** GitLab CI
- **Observability:** Datadog APM + OpenTelemetry + Grafana
- **Secrets:** Azure Key Vault + CSI driver
- **Scaling:** KEDA (trigger en Service Bus queue depth)
- **Service mesh:** Linkerd (mTLS entre servicios)
- **Registry:** Azure Container Registry

---

## Estructura del repo

```
pilon/
├── services/
│   ├── payment-service/
│   ├── card-issuing-service/
│   ├── roundup-engine/
│   ├── investment-router/
│   ├── portfolio-service/
│   ├── auth-service/
│   ├── account-service/
│   ├── notification-service/
│   ├── reconciliation-worker/
│   └── api-gateway/
├── infra/                        ← Jesús owns this
│   ├── terraform/
│   ├── helm/
│   ├── argocd/
│   └── k8s/
├── .github/ (o .gitlab-ci.yml)
├── CHANGELOG.md
├── infra-requirements.md         ← contrato Claude → Jesús
└── PRODUCT_CONTEXT.md            ← este archivo
```

---

## Contrato de comunicación Claude → Jesús

Claude actualiza `infra-requirements.md` cuando necesita algo nuevo de infra.
Jesús solo revisa ese archivo. Claude nunca asume que un recurso existe —
documenta explícitamente lo que necesita.

### infra-requirements.md — secciones obligatorias

```markdown
## Environment variables requeridas
## Puertos expuestos
## Dependencias de sistema (nuevas desde el último release)
## Cambios breaking (requieren acción antes del deploy)
## Estimación de recursos (CPU/RAM por pod)
```

---

## Reglas que Claude debe seguir siempre

1. **Nunca hardcodear secrets.** Referencias a env vars con nombre exacto.
2. **Cada endpoint de pagos tiene idempotency key.** Sin excepción.
3. **El outbox pattern es obligatorio** en payment-service y roundup-engine.
4. **Health checks en todos los servicios:** `/health/live` y `/health/ready`
5. **Métricas Datadog custom** en cada operación de negocio crítica:
   - `pilon.payment.processed` (counter)
   - `pilon.roundup.amount` (histogram)
   - `pilon.investment.executed` (counter)
   - `pilon.reconciliation.discrepancy` (gauge)
6. **OpenTelemetry spans** en todas las operaciones cross-service.
7. **Nunca tocar el directorio `infra/`** — eso es de Jesús.
8. **Tests mínimos:** unit test para la lógica de redondeo (es crítica),
   integration test para el outbox pattern.
9. **CHANGELOG.md** actualizado en cada commit con el formato Keep a Changelog.
10. **Conventional commits:** `feat:`, `fix:`, `chore:`, `perf:`.

---

## Casos edge que Claude debe manejar

### Roundup engine
- Transacción en centavos exactos (ej. $130.00) → roundup = $0, no emitir evento
- Monto de roundup > saldo disponible del usuario → reducir roundup al saldo disponible, no fallar
- Transacción revertida/chargebacks → emitir `RoundupReversed`, restar del wallet

### Investment router
- API de Banxico caída → circuit breaker open, acumular en Redis, retry con backoff
- Threshold de $50 MXN no alcanzado en 30 días → invertir el saldo disponible de todos modos
- Monto muy pequeño (< $1 MXN) → acumular, no invertir todavía

### Payment service
- Pod muere durante procesamiento → idempotency key previene doble cobro al reintentar
- Stripe Issuing timeout → retry con misma idempotency key, máximo 3 intentos

---

## KPIs de negocio (para dashboards Datadog)

| Métrica | Descripción | SLO |
|---|---|---|
| Payment success rate | % de pagos completados | ≥ 99.5% |
| Roundup processing lag | Tiempo txn → roundup acreditado | ≤ 5 segundos p99 |
| Investment execution lag | Tiempo threshold → CETES comprado | ≤ 60 segundos p99 |
| Reconciliation accuracy | % días sin discrepancia | 100% |

---

*Producto ficticio para portfolio SRE. No opera con dinero real.*
*Stack real, problemas reales, infra real.*
