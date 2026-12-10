#!/bin/bash
# Script de respaldo automático para U guide
# Respalda código fuente, base de datos SQLite (uguide.db) y fotos (static/uploads/).
# Las variables pueden sobreescribirse por entorno (útil para pruebas); por defecto
# usan las rutas del informe.

ORIGEN="${ORIGEN:-/mnt/datos_empresa/uguide}"
DESTINO="${DESTINO:-/mnt/datos_empresa/backups}"
DIAS_RETENCION="${DIAS_RETENCION:-7}"
FECHA=$(date +"%Y-%m-%d_%H-%M-%S")
ARCHIVO="backup_uguide_${FECHA}.tar.gz"

# Asegurar que el directorio de respaldos exista
mkdir -p "$DESTINO"

# Empaquetar y comprimir los datos excluyendo el entorno virtual
tar --exclude="venv" -czf "${DESTINO}/${ARCHIVO}" -C "$(dirname "$ORIGEN")" "$(basename "$ORIGEN")"

# Rotación: eliminar respaldos con más de N días de antigüedad (7 por defecto)
find "$DESTINO" -type f -name "backup_uguide_*.tar.gz" -mtime +"$DIAS_RETENCION" -delete
