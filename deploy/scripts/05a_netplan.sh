#!/bin/bash
# PREGUNTA 5(a) - Aplica la configuración de red estática (adaptador puente).
# Edita antes deploy/netplan/01-netcfg.yaml con la IP/gateway reales de tu LAN.
# Usa "netplan try": si pierdes conectividad, revierte solo a los 120 s.
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }
RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
ip -br link | sed 's/^/  /'
[ -f /etc/netplan/01-netcfg.yaml ] && cp -a /etc/netplan/01-netcfg.yaml /etc/netplan/01-netcfg.yaml.bak
install -m 600 "$RAIZ/deploy/netplan/01-netcfg.yaml" /etc/netplan/01-netcfg.yaml
netplan generate
netplan try --timeout 120
ip -br addr
