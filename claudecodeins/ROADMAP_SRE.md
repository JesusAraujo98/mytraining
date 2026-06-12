# Roadmap SRE hands-on — Pilón

> Cada fase tiene un problema de infra real que tú resuelves.
> Claude despliega el servicio que lo necesita para que no estés
> practicando en el vacío — siempre hay algo corriendo que depende
> de lo que acabas de construir.

---

## Fase 1 — Fundación (semanas 1–2)
**Objetivo:** AKS corriendo, primer servicio deployado, puedes hacer `kubectl get pods`

### Tú construyes:
- [ ] Azure CLI + Terraform instalados y autenticados
- [ ] Resource Group + VNet + subnets (pública y privada) con Terraform
- [ ] AKS cluster básico (1 node pool, 2 nodos D4s v3) con Terraform
- [ ] Azure Container Registry vinculado al AKS
- [ ] `kubectl` configurado, acceso al cluster confirmado

### Claude despliega:
- `auth-service` — el más simple, sin dependencias externas complejas
- Solo necesita PostgreSQL (Azure DB for PostgreSQL flexible server)
- Te da el primer `infra-requirements.md` real que tienes que satisfacer

### Qué aprendes:
- Terraform basics: providers, resources, state, plan/apply
- AKS networking: VNet integration, node pools
- ACR: build, push, pull desde AKS con managed identity

### Checkpoint: puedes responder en entrevista
*"Provisiono infra con Terraform, el state lo guardo en Azure Blob Storage
con locking via lease. El AKS usa managed identity para pullear imágenes
del ACR sin credentials hardcodeadas."*

---

## Fase 2 — Datos y secrets (semanas 3–4)
**Objetivo:** El stack de datos corriendo, secrets manejados correctamente

### Tú construyes:
- [ ] Azure Database for PostgreSQL Flexible Server (HA, private endpoint)
- [ ] Azure Cache for Redis (con TLS, private endpoint)
- [ ] Azure Key Vault + CSI driver en AKS (secrets como volúmenes en pods)
- [ ] Azure Service Bus (namespace + 3 topics: payments, roundups, investments)
- [ ] Network policies en K8s (pods solo hablan con quien deben)

### Claude despliega:
- `account-service` + `payment-service` básico
- Usa PostgreSQL, Redis, Key Vault, y Service Bus
- El `infra-requirements.md` va a pedir exactamente los recursos que acabas de crear

### Qué aprendes:
- Private endpoints: por qué las DBs no tienen IP pública
- CSI driver: cómo los pods leen secrets de Key Vault sin env vars en claro
- Network policies: zero-trust entre pods
- Service Bus: topics, subscriptions, dead-letter queues

### Checkpoint: puedes responder en entrevista
*"Los secrets nunca están en el código ni en env vars en el Deployment YAML.
Uso el CSI driver de Key Vault — el pod monta los secrets como archivos en
un volumen tmpfs que solo existe en memoria."*

---

## Fase 3 — Observability (semanas 5–6)
**Objetivo:** Ves qué está pasando dentro del cluster en tiempo real

### Tú construyes:
- [ ] Datadog agent en AKS (DaemonSet via Helm)
- [ ] OpenTelemetry collector (sidecar pattern)
- [ ] Dashboards en Datadog: los 4 KPIs del producto
- [ ] Alertas: payment success rate < 99.5%, roundup lag > 5s
- [ ] Distributed tracing: trace completo de un pago de punta a punta

### Claude despliega:
- `roundup-engine` con métricas Datadog custom ya instrumentadas
- El código ya tiene los OTel spans — tú solo configuras el collector
- Va a generar tráfico de prueba para que veas las métricas aparecer

### Qué aprendes:
- DaemonSet vs Deployment: por qué el agent corre en cada nodo
- OTel: spans, traces, context propagation entre servicios
- SLOs en Datadog: cómo defines error budget
- Log correlation: conectar un log con su trace ID

### Checkpoint: puedes responder en entrevista
*"Tengo trazas distribuidas end-to-end con OpenTelemetry. Puedo tomar
cualquier transacción fallida, buscar su trace ID en Datadog, y ver
exactamente en qué microservicio falló y cuánto tiempo tomó cada hop."*

---

## Fase 4 — GitOps y CI/CD (semanas 7–8)
**Objetivo:** Un push a main deploya automáticamente sin que toques nada

### Tú construyes:
- [ ] GitLab CI pipeline: build → test → push image → update Helm values
- [ ] ArgoCD instalado en AKS (Helm)
- [ ] ArgoCD Application apuntando al repo de Helm charts
- [ ] Helm charts para los 5 servicios corriendo
- [ ] Staging environment (namespace separado en el mismo cluster)

### Claude despliega:
- `investment-router` + `portfolio-service`
- El agente autónomo empieza a correr: push diario automático
- Tú ves los PRs aparecer, ArgoCD los detecta y deploya

### Qué aprendes:
- GitOps: el repo ES la fuente de verdad, no `kubectl apply` manual
- ArgoCD: sync policies, self-heal, rollback
- Helm: templates, values por environment, hooks
- Image tagging strategy: `git sha` como tag, no `latest`

### Checkpoint: puedes responder en entrevista
*"Usamos GitOps con ArgoCD. Nadie hace kubectl apply manual en producción.
Cualquier cambio va por PR, el pipeline construye la imagen con el git SHA
como tag, actualiza el values.yaml, y ArgoCD detecta el drift y sincroniza."*

---

## Fase 5 — Reliability avanzada (semanas 9–10)
**Objetivo:** El sistema se cura solo y escala antes de que el usuario lo sienta

### Tú construyes:
- [ ] KEDA instalado en AKS, ScaledObject para roundup-engine
  (trigger: Service Bus queue depth > 100 mensajes)
- [ ] PodDisruptionBudget para payment-service (mínimo 2 pods siempre)
- [ ] Liveness y readiness probes tuneados (no los defaults)
- [ ] Pod topology spread constraints (pods en diferentes nodos)
- [ ] CronJob para reconciliation-worker (2am hora MX)
- [ ] Simula spike de quincena con k6 y verifica que KEDA escala

### Claude despliega:
- `reconciliation-worker` con lógica completa
- Load test scripts k6 para simular el spike

### Qué aprendes:
- KEDA: event-driven autoscaling vs HPA basado en CPU
- PDB: por qué es crítico en sistemas de pagos
- Chaos: qué pasa cuando matas un pod durante un pago
- k6: load testing, VUs, ramp-up, métricas custom

### Checkpoint: puedes responder en entrevista
*"En días de quincena el volumen sube 10x en minutos. HPA con CPU no
reacciona a tiempo — hay 2-3 minutos de lag. Con KEDA y trigger en el
queue depth de Service Bus, los nuevos pods están listos en 45 segundos
desde que empieza el spike."*

---

## Fase 6 — Security hardening (semana 11–12)
**Objetivo:** El cluster pasa un audit básico de seguridad

### Tú construyes:
- [ ] Linkerd instalado (mTLS automático entre todos los pods)
- [ ] OPA Gatekeeper: policy que rechaza pods sin resource limits
- [ ] Falco: detección de comportamiento anómalo en runtime
- [ ] Trivy en el pipeline: si la imagen tiene CVEs críticos, el build falla
- [ ] Pod Security Standards: baseline en todos los namespaces
- [ ] Azure Defender for Containers activado

### Qué aprendes:
- mTLS: por qué no basta con TLS en el ingress
- Policy as code: OPA/Gatekeeper vs Kyverno
- Runtime security: qué puede detectar Falco que un scanner estático no puede
- Supply chain security: firmar imágenes con Cosign

### Checkpoint: puedes responder en entrevista
*"Todo el tráfico entre pods está cifrado con mTLS via Linkerd — ni siquiera
los admins del cluster pueden sniffear tráfico interno. Tengo OPA Gatekeeper
que rechaza en admission cualquier pod sin resource limits, y Falco que
alerta si un proceso intenta escribir fuera de su directorio esperado."*

---

## Stack completo al terminar el roadmap

```
Terraform          → IaC, todo el plano de infra versionado
AKS                → orquestación, 4 node pools por dominio
ArgoCD             → GitOps, nadie toca prod manualmente
KEDA               → autoscaling event-driven
Linkerd            → service mesh, mTLS
Datadog + OTel     → observability completa
Key Vault CSI      → secrets sin hardcodear
OPA Gatekeeper     → policy as code
Falco              → runtime security
k6                 → load testing con scripts reales
```

Eso es exactamente el stack que piden los JDs de Senior SRE / Platform Engineer
en empresas como Stripe, Cloudflare, Shopify, y cualquier fintech seria.

---

## Cómo usar este roadmap

Cada fase tiene un README propio en `infra/terraform/fase-N/README.md`
que Claude va a generar con instrucciones paso a paso.

Tú le dices a Claude: *"estoy en la fase 2, necesito el README para
provisionar PostgreSQL con Terraform en Azure"* y Claude lo genera
con el contexto completo del producto Pilón.
