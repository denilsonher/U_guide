#!/bin/bash
# PREGUNTA 5(d) - Se ejecuta desde OTRO equipo de la LAN (cliente): acceso permitido y bloqueo de puertos.
# Uso: ./05d_verify_lan.sh [IP_DEL_SERVIDOR]      (por defecto 192.168.1.50)
IP="${1:-192.168.1.50}"
echo "== 1. Acceso permitido: http://$IP:5001/ =="
curl -s -m 5 -o /dev/null -w "HTTP %{http_code}\n" "http://$IP:5001/" || echo "Sin respuesta"
curl -s -m 5 "http://$IP:5001/health"; echo
echo "== 2. Puertos: 22 y 5001 deben estar 'open'; 8080 y 3306 'filtered' =="
if command -v nmap >/dev/null; then
    nmap -Pn -p 22,5001,8080,3306 "$IP"
else
    for p in 22 5001 8080 3306; do
        if nc -zv -w 3 "$IP" "$p" 2>&1 | grep -qiE 'succeeded|open'; then echo "puerto $p: open"; else echo "puerto $p: filtered/cerrado (timeout sin respuesta)"; fi
    done
fi
