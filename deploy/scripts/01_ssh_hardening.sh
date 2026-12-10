#!/bin/bash
# PREGUNTA 1 - Hardening de SSH: PermitRootLogin no, PasswordAuthentication no, PubkeyAuthentication yes
# Uso (en el servidor):  sudo ./01_ssh_hardening.sh [usuario]
# ANTES: copia tu llave pública desde el anfitrión:
#   ssh-keygen -t ed25519 -C "admin_uguide@ucatec"
#   ssh-copy-id -p 2222 usuario@127.0.0.1
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Ejecuta con sudo."; exit 1; }

USUARIO="${1:-${SUDO_USER:-ubuntu}}"
CONF=/etc/ssh/sshd_config
HOME_USR=$(getent passwd "$USUARIO" | cut -d: -f6)
KEYS="$HOME_USR/.ssh/authorized_keys"

# Salvavidas: si no hay llave instalada, desactivar contraseñas dejaría al admin sin acceso.
if [ ! -s "$KEYS" ]; then
    echo "ERROR: $KEYS no existe o está vacío. Instala primero tu llave pública (ssh-copy-id)."
    exit 1
fi

cp -a "$CONF" "${CONF}.bak.$(date +%Y%m%d%H%M%S)"

set_directiva() {   # set_directiva Clave valor  -> reemplaza (aunque esté comentada) o agrega
    local clave="$1" valor="$2"
    if grep -qE "^[#[:space:]]*${clave}[[:space:]]" "$CONF"; then
        sed -i -E "s|^[#[:space:]]*${clave}[[:space:]].*|${clave} ${valor}|" "$CONF"
    else
        echo "${clave} ${valor}" >> "$CONF"
    fi
}
set_directiva PermitRootLogin no
set_directiva PasswordAuthentication no
set_directiva PubkeyAuthentication yes

# Ubuntu/cloud-init suele traer overrides en sshd_config.d que ganan sobre sshd_config
if ls /etc/ssh/sshd_config.d/*.conf >/dev/null 2>&1; then
    sed -i -E 's|^[[:space:]]*PasswordAuthentication[[:space:]]+yes|PasswordAuthentication no|' /etc/ssh/sshd_config.d/*.conf
fi

# Validar sintaxis ANTES de reiniciar (evita quedar fuera del servidor)
sshd -t && systemctl restart ssh
echo "== Configuración efectiva =="
sshd -T | grep -Ei '^(permitrootlogin|passwordauthentication|pubkeyauthentication) '
echo
echo "Comprobación desde el anfitrión (debe responder 'Permission denied (publickey)'):"
echo "  ssh -o PubkeyAuthentication=no -p 2222 $USUARIO@127.0.0.1"
