# main.tf — Resource Group + networking
#
# Arquitectura de red:
#
#   VNet 10.10.0.0/16 (pilon-vnet)
#   ├── 10.10.1.0/24  aks-subnet      → nodos del cluster
#   └── 10.10.2.0/24  data-subnet     → PostgreSQL, Redis (Fase 2, private endpoints)
#
# Por qué subnets separadas: en la Fase 2 vas a poner Network Security Groups
# distintos en cada una. La subnet de datos NUNCA acepta tráfico de internet,
# solo de la subnet de AKS. Eso es defensa en profundidad y es una pregunta
# clásica de entrevista ("cómo aislas el data plane").

resource "azurerm_resource_group" "main" {
  name     = "${var.project}-${var.environment}-rg"
  location = var.location
  tags     = var.tags
}

resource "azurerm_virtual_network" "main" {
  name                = "${var.project}-vnet"
  location            = azurerm_resource_group.main.location
  resource_group_name = azurerm_resource_group.main.name
  address_space       = [var.vnet_cidr]
  tags                = var.tags
}

resource "azurerm_subnet" "aks" {
  name                 = "aks-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = [var.aks_subnet_cidr]
}

resource "azurerm_subnet" "data" {
  name                 = "data-subnet"
  resource_group_name  = azurerm_resource_group.main.name
  virtual_network_name = azurerm_virtual_network.main.name
  address_prefixes     = [var.data_subnet_cidr]

  # Necesario para private endpoints de PostgreSQL Flexible en Fase 2
  service_endpoints = ["Microsoft.Storage"]

  delegation {
    name = "postgres-delegation"
    service_delegation {
      name = "Microsoft.DBforPostgreSQL/flexibleServers"
      actions = [
        "Microsoft.Network/virtualNetworks/subnets/join/action",
      ]
    }
  }
}
