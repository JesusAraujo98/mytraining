# outputs.tf — lo que necesitas después del apply

output "resource_group_name" {
  value = azurerm_resource_group.main.name
}

output "aks_cluster_name" {
  value = azurerm_kubernetes_cluster.main.name
}

output "acr_login_server" {
  description = "El registry donde Claude pushea las imágenes de los servicios"
  value       = azurerm_container_registry.main.login_server
}

output "aks_oidc_issuer_url" {
  description = "Lo necesitas en Fase 2 para workload identity con Key Vault"
  value       = azurerm_kubernetes_cluster.main.oidc_issuer_url
}

output "kubeconfig_command" {
  description = "Corre esto para configurar kubectl"
  value       = "az aks get-credentials --resource-group ${azurerm_resource_group.main.name} --name ${azurerm_kubernetes_cluster.main.name}"
}

output "stop_cluster_command" {
  description = "TU MEJOR AMIGO — corre esto al terminar cada sesión"
  value       = "az aks stop --resource-group ${azurerm_resource_group.main.name} --name ${azurerm_kubernetes_cluster.main.name}"
}

output "start_cluster_command" {
  description = "Para arrancar la siguiente sesión (~3 min)"
  value       = "az aks start --resource-group ${azurerm_resource_group.main.name} --name ${azurerm_kubernetes_cluster.main.name}"
}
