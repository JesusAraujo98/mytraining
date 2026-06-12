# versions.tf — providers y backend
#
# NOTA sobre el backend: la primera vez que corras esto, el state se guarda
# local (terraform.tfstate en este directorio). Eso está bien para empezar.
# En la Fase 2 migramos el state a Azure Blob Storage con locking — es parte
# del aprendizaje hacerlo en ese orden para que entiendas POR QUÉ el remote
# state importa (spoiler: cuando borres tu laptop o trabajes desde otra máquina).

terraform {
  required_version = ">= 1.7.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }

  # Fase 2: descomenta esto y corre `terraform init -migrate-state`
  # backend "azurerm" {
  #   resource_group_name  = "pilon-tfstate-rg"
  #   storage_account_name = "pilontfstate"        # debe ser único global
  #   container_name       = "tfstate"
  #   key                  = "fase1.terraform.tfstate"
  # }
}

provider "azurerm" {
  features {
    resource_group {
      # Permite destruir el RG aunque tenga recursos — útil para aprender,
      # PELIGROSO en prod. En la Fase 6 lo cambiamos a false y hablamos de por qué.
      prevent_deletion_if_contains_resources = false
    }
  }
}
