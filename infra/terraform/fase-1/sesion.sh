#!/usr/bin/env bash
# sesion.sh — prende/apaga tu ambiente de estudio
#
# Uso:
#   ./sesion.sh start    → prende el cluster (~3 min)
#   ./sesion.sh stop     → apaga el cluster (deja de cobrar nodos)
#   ./sesion.sh status   → estado actual + gasto estimado del día
#   ./sesion.sh costs    → cuánto crédito llevas gastado este mes

set -euo pipefail

RG="pilon-dev-rg"
CLUSTER="pilon-dev-aks"

case "${1:-status}" in

  start)
    echo "🚀 Prendiendo el cluster (toma ~3 minutos)..."
    az aks start --resource-group "$RG" --name "$CLUSTER"
    az aks get-credentials --resource-group "$RG" --name "$CLUSTER" --overwrite-existing
    echo ""
    echo "✓ Cluster listo. Nodos:"
    kubectl get nodes
    echo ""
    echo "⏰ Recuerda: ./sesion.sh stop al terminar"
    ;;

  stop)
    echo "🛑 Apagando el cluster..."
    az aks stop --resource-group "$RG" --name "$CLUSTER"
    echo "✓ Cluster apagado. Los nodos ya no cobran."
    echo "  (El storage de discos sigue costando ~\$0.10/día — es normal)"
    ;;

  status)
    STATE=$(az aks show --resource-group "$RG" --name "$CLUSTER" --query "powerState.code" -o tsv 2>/dev/null || echo "NotFound")
    if [[ "$STATE" == "Running" ]]; then
      echo "🟢 Cluster ENCENDIDO — está cobrando ~\$0.10/hora"
      kubectl get nodes 2>/dev/null || true
    elif [[ "$STATE" == "Stopped" ]]; then
      echo "⚪ Cluster apagado — solo storage (~\$0.10/día)"
    else
      echo "❓ Cluster no encontrado. ¿Ya corriste terraform apply?"
    fi
    ;;

  costs)
    echo "💰 Gasto del mes actual:"
    az consumption usage list \
      --start-date "$(date -d "$(date +%Y-%m-01)" +%Y-%m-%d 2>/dev/null || date -v1d +%Y-%m-%d)" \
      --end-date "$(date +%Y-%m-%d)" \
      --query "[].{Servicio:instanceName, Costo:pretaxCost}" \
      -o table 2>/dev/null || \
      echo "  (El API de consumption a veces tarda 24h en reflejar datos."
    echo "   Para el dato exacto: portal.azure.com → Cost Management)"
    ;;

  *)
    echo "Uso: ./sesion.sh {start|stop|status|costs}"
    exit 1
    ;;
esac
