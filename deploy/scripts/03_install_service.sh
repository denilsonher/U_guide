#!/bin/bash
# PREGUNTA 3 - Despliega U guide en /mnt/datos_empresa/uguide y lo registra como servicio systemd.
# Uso (desde la raíz del proyecto o desde deploy/scripts):  sudo ./03_install_service.sh
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }

RAIZ="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"     # raíz del proyecto
DEST=/mnt/datos_empresa/uguide
USUARIO=ubuntu

mountpoint -q /mnt/datos_empresa || { echo "ERROR: /mnt/datos_empresa no está montado (ejecuta 02_lvm_setup.sh)."; exit 1; }
id "$USUARIO" >/dev/null 2>&1 || { echo "ERROR: no existe el usuario '$USUARIO' (edita deploy/systemd/uguide.service)."; exit 1; }

apt-get install -y python3-venv python3-pip rsync
mkdir -p "$DEST"
rsync -a --exclude '.git' --exclude 'venv' --exclude '__pycache__' --exclude '*.db' --exclude 'deploy' --exclude 'docs' "$RAIZ"/ "$DEST"/
mkdir -p "$DEST/static/uploads"

python3 -m venv "$DEST/venv"
"$DEST/venv/bin/pip" install --upgrade pip
"$DEST/venv/bin/pip" install -r "$DEST/requirements.txt"
chown -R "$USUARIO:$USUARIO" "$DEST"

install -m 644 "$RAIZ/deploy/systemd/uguide.service" /etc/systemd/system/uguide.service
systemctl daemon-reload                 # 1. recargar unidades
systemctl enable uguide.service         # 2. arranque automático
systemctl start uguide.service          # 3. iniciar ahora
sleep 2
systemctl --no-pager status uguide.service | head -n 12
echo; curl -fsS http://127.0.0.1:5001/health && echo
