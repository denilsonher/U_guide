#!/bin/bash
# PREGUNTA 5(b) - Persistencia del montaje en /etc/fstab usando UUID + validación con "mount -a".
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }
DEV=/dev/vg_datos/lv_startup; PUNTO=/mnt/datos_empresa

UUID=$(blkid -s UUID -o value "$DEV")
[ -n "$UUID" ] || { echo "No se pudo leer el UUID de $DEV"; exit 1; }
echo "UUID de $DEV: $UUID"

if grep -qE "[[:space:]]${PUNTO}[[:space:]]" /etc/fstab; then
    echo "Ya existe una entrada para $PUNTO en /etc/fstab; no se modifica."
else
    cp -a /etc/fstab /etc/fstab.bak
    echo "UUID=${UUID}  ${PUNTO}  ext4  defaults  0  2" >> /etc/fstab
    echo "Línea agregada."
fi

# Comando preventivo: detecta errores ANTES de reiniciar (evita caer en Emergency Mode)
mount -a && echo "mount -a: sin errores." || { echo "ERROR en fstab. Restaura: cp /etc/fstab.bak /etc/fstab"; exit 1; }
findmnt "$PUNTO"
