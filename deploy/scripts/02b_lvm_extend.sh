#!/bin/bash
# PREGUNTA 2(d) - Expansión en caliente +3G (sin desmontar ni detener la aplicación)
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }
echo "== Antes =="; df -h /mnt/datos_empresa
lvextend -L +3G -r /dev/vg_datos/lv_startup     # -r (--resizefs): redimensiona LV y ext4 a la vez
echo "== Después =="; df -h /mnt/datos_empresa
