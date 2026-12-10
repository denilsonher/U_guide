#!/bin/bash
# PREGUNTA 2 - LVM: PV -> VG (vg_datos) -> LV (lv_startup 5G) -> ext4 -> /mnt/datos_empresa
# Uso:  sudo ./02_lvm_setup.sh [/dev/sdb]
# ATENCIÓN: formatea el disco indicado. Se niega si detecta datos (usa FORZAR=1 para ignorar).
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }

DISCO="${1:-/dev/sdb}"
VG=vg_datos; LV=lv_startup; TAM=5G; PUNTO=/mnt/datos_empresa

lsblk "$DISCO" >/dev/null 2>&1 || { echo "No existe $DISCO. Revisa 'lsblk'."; exit 1; }
if [ "${FORZAR:-0}" != "1" ] && { [ -n "$(blkid -o value -s TYPE "$DISCO" 2>/dev/null || true)" ] || [ "$(lsblk -n "$DISCO" | wc -l)" -gt 1 ]; }; then
    echo "ERROR: $DISCO ya tiene particiones o un sistema de archivos. Abortando para no perder datos."
    echo "       (Si estás seguro: FORZAR=1 sudo $0 $DISCO)"; exit 1
fi
command -v pvcreate >/dev/null || apt-get install -y lvm2

lsblk
pvcreate "$DISCO"                       # 1. Volumen Físico
vgcreate "$VG" "$DISCO"                 # 2. Grupo de Volúmenes
lvcreate -L "$TAM" -n "$LV" "$VG"       # 3. Volumen Lógico de 5 GB
mkfs.ext4 "/dev/$VG/$LV"                # formateo ext4
mkdir -p "$PUNTO"
mount "/dev/$VG/$LV" "$PUNTO"
echo "Listo. Montado en $PUNTO:"; df -h "$PUNTO"
echo "Siguiente: ./05b_fstab.sh (persistencia) y ./03_install_service.sh"
