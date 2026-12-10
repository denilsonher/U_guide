# Despliegue de U guide en Ubuntu Server (SIS222)

Implementa el *Informe Técnico de Laboratorio* (`docs/informe_tecnico_SIS222.md`).
Cada pregunta del informe tiene su archivo de configuración y/o script en esta carpeta.

| Pregunta | Tema | Archivos |
|---|---|---|
| 1 | SSH con llaves Ed25519 y hardening | `scripts/01_ssh_hardening.sh` |
| 2 | LVM, ext4 y expansión en caliente | `scripts/02_lvm_setup.sh`, `scripts/02b_lvm_extend.sh` |
| 3 | Servicio systemd y crash test | `systemd/uguide.service`, `scripts/03_install_service.sh`, `scripts/03b_crash_test.sh` |
| 4 | Respaldos con cron y rotación | `scripts/backup_startup.sh`, `cron/uguide-backup.cron`, `scripts/04_backup_cron.sh` |
| 5 | Netplan, fstab (UUID) y UFW | `netplan/01-netcfg.yaml`, `scripts/05a_netplan.sh`, `05b_fstab.sh`, `05c_ufw.sh`, `05d_verify_lan.sh` |

## Orden de ejecución (en la VM, desde la raíz del proyecto)

```bash
# --- En el anfitrión (PowerShell / Linux / macOS) ---
ssh-keygen -t ed25519 -C "admin_uguide@ucatec"
ssh-copy-id -p 2222 usuario@127.0.0.1          # (Windows: ver informe, pregunta 1b)

# --- En el servidor Ubuntu ---
sudo ./deploy/scripts/01_ssh_hardening.sh      # P1: PermitRootLogin no / PasswordAuthentication no
lsblk                                          # P2: identifica el disco nuevo (sdb, 10G)
sudo ./deploy/scripts/02_lvm_setup.sh /dev/sdb # P2: pvcreate, vgcreate vg_datos, lvcreate 5G, ext4, mount
sudo ./deploy/scripts/05b_fstab.sh             # P5b: persistencia con UUID + mount -a
sudo ./deploy/scripts/03_install_service.sh    # P3: despliega en /mnt/datos_empresa/uguide + systemd
sudo ./deploy/scripts/04_backup_cron.sh        # P4: backup cada 2 h + prueba manual
sudo ./deploy/scripts/02b_lvm_extend.sh        # P2d: lvextend -L +3G -r (4.9G -> 7.9G)
sudo ./deploy/scripts/03b_crash_test.sh        # P3d: kill -9 y reinicio automático
sudo ./deploy/scripts/05a_netplan.sh           # P5a: IP estática (tras cambiar a Adaptador Puente)
sudo ./deploy/scripts/05c_ufw.sh               # P5c: 22, 80, 5001 (SSH primero)

# --- Desde OTRO equipo de la LAN ---
./deploy/scripts/05d_verify_lan.sh 192.168.1.50
ssh -o PubkeyAuthentication=no -p 2222 usuario@127.0.0.1   # P1d: debe dar "Permission denied (publickey)"
```

## Qué esperar (evidencias para el informe)

- `sshd -T | grep -Ei 'permitrootlogin|passwordauthentication|pubkeyauthentication'` → `no / no / yes`.
- `df -h /mnt/datos_empresa` → `4.9G` antes y `7.9G` después de `lvextend`.
- `journalctl -u uguide.service` → `Main process exited, code=killed, status=9/KILL`, luego `Scheduled restart job` y un PID nuevo.
- `ls -lh /mnt/datos_empresa/backups/` → `backup_uguide_AAAA-MM-DD_HH-MM-SS.tar.gz`.
- `sudo ufw status verbose` → 22, 80 y 5001 permitidos; `nmap` muestra `8080` como `filtered`.
- `curl http://192.168.1.50:5001/health` → `{"app":"U guide","status":"ok"}`.

## Notas importantes

- **Usuario del servicio**: la unidad usa `User=ubuntu` (como en el informe). Si tu usuario es otro, edita `systemd/uguide.service` y la variable `USUARIO` de `03_install_service.sh`.
- **Red**: `01-netcfg.yaml` usa `enp0s3` y `192.168.1.50/24`. Confirma tu interfaz con `ip -br link` y ajusta IP/gateway a la red de UCATEC. `05a_netplan.sh` usa `netplan try` (se revierte solo a los 120 s si pierdes conexión).
- **Seguridad de scripts**: `01` se niega a actuar si no hay llave pública instalada (evita quedarte sin acceso); `02_lvm_setup.sh` se niega a formatear un disco que ya tenga datos; `05b` valida con `mount -a` antes de reiniciar.
- **Dos workers de Gunicorn**: la base SQLite se inicializa con un bloqueo de escritura, así que no se duplican los datos de ejemplo al arrancar.
- **Puerto 5001 abierto a toda la LAN**: es lo que pide el informe; en producción real conviene un proxy inverso (Nginx en el 80) y cerrar el 5001.
