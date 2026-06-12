# aks.tf — el cluster, optimizado para créditos limitados
#
# Decisiones de diseño (apréndetelas, son material de entrevista):
#
# 1. sku_tier = "Free"
#    El control plane es gratis sin SLA. Para aprender no necesitas el SLA
#    de 99.95%. En prod SIEMPRE Standard ($73/mes) porque sin SLA el API
#    server puede tener downtime sin compensación.
#
# 2. Standard_B2s (burstable)
#    Los B-series acumulan créditos de CPU cuando están idle y los gastan
#    en bursts. Perfecto para dev: la mayoría del tiempo tus pods están
#    idle y cuando deployeas algo el burst absorbe el pico.
#
# 3. azure CNI overlay vs kubenet
#    Usamos Azure CNI Overlay: los pods obtienen IPs de un CIDR privado
#    separado (no consumen IPs de la subnet). kubenet está deprecado,
#    y CNI tradicional consume una IP de subnet POR POD — con /24 te
#    quedas sin IPs rápido. Overlay es el balance correcto.
#
# 4. SystemAssigned identity
#    El cluster usa managed identity en vez de service principal.
#    Cero secrets que rotar. El acrpull role assignment de abajo es
#    lo que permite pullear imágenes del ACR sin docker login.

resource "azurerm_kubernetes_cluster" "main" {
  name                = "${var.project}-${var.environment}-aks"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  dns_prefix          = "${var.project}-${var.environment}"
  kubernetes_version  = var.kubernetes_version

  sku_tier = "Free"

  default_node_pool {
    name           = "system"
    node_count     = var.node_count
    vm_size        = var.node_vm_size
    vnet_subnet_id = azurerm_subnet.aks.id

    # Permite que el autoscaler NO esté activo aún — en Fase 5 lo activamos
    # con KEDA y aprenderás la diferencia entre cluster autoscaler y KEDA
    auto_scaling_enabled = false

    # Disco efímero del OS en el SSD local del VM = gratis y más rápido
    # que managed disk. Si el nodo muere, el disco muere — está bien,
    # los nodos son ganado, no mascotas.
    os_disk_type    = "Ephemeral"
    os_disk_size_gb = 30

    upgrade_settings {
      max_surge = "10%"
    }
  }

  identity {
    type = "SystemAssigned"
  }

  network_profile {
    network_plugin      = "azure"
    network_plugin_mode = "overlay"
    network_policy      = "calico" # necesario para Network Policies en Fase 2
    pod_cidr            = "192.168.0.0/16"
    service_cidr        = "172.16.0.0/16"
    dns_service_ip      = "172.16.0.10"
  }

  # OIDC + workload identity: necesario en Fase 2 para que los pods
  # se autentiquen contra Key Vault sin secrets
  oidc_issuer_enabled       = true
  workload_identity_enabled = true

  tags = var.tags

  lifecycle {
    ignore_changes = [
      # az aks stop/start cambia el estado — sin esto, terraform plan
      # querría "arreglar" el cluster apagado cada vez
      default_node_pool[0].node_count,
    ]
  }
}

# ── Azure Container Registry ─────────────────────────────────────────────────

resource "azurerm_container_registry" "main" {
  name                = "${var.project}${var.environment}acr" # sin guiones, ACR no los permite
  resource_group_name = azurerm_resource_group.main.name
  location            = azurerm_resource_group.main.location
  sku                 = "Basic" # $0.167/día, suficiente para 10GB de imágenes
  admin_enabled       = false   # NUNCA true — usamos managed identity

  tags = var.tags
}

# El kubelet del cluster puede pullear imágenes del ACR sin credentials.
# Esto es lo que reemplaza el "docker login" — managed identity + RBAC.
resource "azurerm_role_assignment" "aks_acr_pull" {
  scope                            = azurerm_container_registry.main.id
  role_definition_name             = "AcrPull"
  principal_id                     = azurerm_kubernetes_cluster.main.kubelet_identity[0].object_id
  skip_service_principal_aad_check = true
}
