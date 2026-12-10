#!/bin/bash
# PREGUNTA 5(c) - Cortafuegos UFW. REGLA DE ORO: permitir SSH (22/tcp) ANTES de "ufw enable".
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }
command -v ufw >/dev/null || apt-get install -y ufw

ufw default deny incoming
ufw default allow outgoing

ufw allow 22/tcp        # SSH  (SIEMPRE primero)
ufw allow 80/tcp        # HTTP / proxy inverso
ufw allow 5001/tcp      # U guide (Flask/Gunicorn)

ufw --force enable      # --force: no pregunta (la regla 22 ya está cargada)
ufw status verbose
