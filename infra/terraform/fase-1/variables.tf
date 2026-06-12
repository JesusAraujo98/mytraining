# variables.tf — todas las variables del stack Fase 1

variable "project" {
  description = "Nombre del proyecto, se usa como prefijo en todos los recursos"
  type        = string
  default     = "pilon"
}

variable "environment" {
  description = "Ambiente: dev, staging, prod"
  type        = string
  default     = "dev"
}

variable "location" {
  description = "Región de Azure. mexicocentral si está disponible en tu suscripción, si no eastus2 (más barato que eastus)"
  type        = string
  default     = "eastus2"
}

variable "kubernetes_version" {
  description = "Versión de K8s. Checa las disponibles con: az aks get-versions --location eastus2 -o table"
  type        = string
  default     = "1.35"
}

variable "node_vm_size" {
  description = "Tamaño de los nodos. B2s = 2 vCPU 4GB, el sweet spot para aprender (~$0.046/hr)"
  type        = string
  default     = "Standard_D2s_v3"
}

variable "node_count" {
  description = "Nodos iniciales. 2 es el mínimo útil para practicar pod scheduling y disruptions"
  type        = number
  default     = 2
}

variable "vnet_cidr" {
  description = "CIDR de la VNet principal"
  type        = string
  default     = "10.10.0.0/16"
}

variable "aks_subnet_cidr" {
  description = "Subnet para los nodos de AKS"
  type        = string
  default     = "10.10.1.0/24"
}

variable "data_subnet_cidr" {
  description = "Subnet para bases de datos (Fase 2, la creamos ya para no reestructurar después)"
  type        = string
  default     = "10.10.2.0/24"
}

variable "tags" {
  description = "Tags comunes — SIEMPRE taggea todo, es lo primero que revisa un auditor de costos"
  type        = map(string)
  default = {
    project     = "pilon"
    managed_by  = "terraform"
    environment = "dev"
    owner       = "jesus"
    purpose     = "sre-portfolio"
  }
}
