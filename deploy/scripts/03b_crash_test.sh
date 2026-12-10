#!/bin/bash
# PREGUNTA 3(d) - Prueba de choque: SIGKILL al proceso principal y verificación del reinicio automático.
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }
PID1=$(systemctl show -p MainPID --value uguide.service)
[ "$PID1" != "0" ] || { echo "El servicio no está activo."; exit 1; }
echo "PID actual: $PID1  -> kill -9"
kill -9 "$PID1"
echo "Esperando 4 s (RestartSec=3s)..."; sleep 4
PID2=$(systemctl show -p MainPID --value uguide.service)
echo "PID nuevo: $PID2"
journalctl -u uguide.service -n 15 --no-pager
if [ "$PID2" != "0" ] && [ "$PID2" != "$PID1" ]; then
    echo "RESULTADO: OK - systemd reinició el servicio con un nuevo PID."
else
    echo "RESULTADO: FALLO - el servicio no se reinició."; exit 1
fi
