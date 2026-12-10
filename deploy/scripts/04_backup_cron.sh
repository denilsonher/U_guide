#!/bin/bash
# PREGUNTA 4 - Instala el script de respaldo, le da permiso de ejecución y programa cron cada 2 horas.
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

install -m 755 "$AQUI/backup_startup.sh" /usr/local/bin/backup_startup.sh
chmod +x /usr/local/bin/backup_startup.sh          # sin el bit x, cron fallaría con "Permission denied"

LINEA='0 */2 * * * /usr/local/bin/backup_startup.sh'
( crontab -l 2>/dev/null | grep -vF 'backup_startup.sh' || true; echo "$LINEA" ) | crontab -
echo "== crontab de root =="; crontab -l

echo "== Respaldo manual de prueba =="
/usr/local/bin/backup_startup.sh
ls -lh /mnt/datos_empresa/backups/
