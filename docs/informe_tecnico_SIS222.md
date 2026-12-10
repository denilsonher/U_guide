# UNIVERSIDAD DE CIENCIAS Y ARTE DE BOLIVIA (UCATEC)
**FACULTAD DE INGENIERÍA Y ARQUITECTURA — INGENIERÍA DE SISTEMAS**

* **Asignatura:** Sistemas Operativos (SIS222)
* **Docente Titular:** Oliver Camacho Velasco
* **Modalidad:** Tarea Práctica de Desarrollo Extraclase / Reporte Técnico de Laboratorio (Bloque A)
* **Aplicación Desplegada:** **U guide** (`app.py`, SQLite `uguide.db`, puerto `5001` y directorio `static/uploads/`)

---

## PREGUNTA 1: Despliegue de Servidor Linux Headless y Hardening SSH Criptográfico
**Tema:** Laboratorio del Día 12 (Sistemas Operativos para Servidor y Seguridad de Acceso Remoto)

### a) Justificación técnica de Ubuntu Server en modo *headless*
* **Impacto en la memoria RAM del equipo anfitrión:** Un entorno de escritorio moderno (GNOME/KDE) consume entre 1.2 GB y 2.5 GB de RAM solo para gestionar el servidor gráfico (X11/Wayland), gestores de ventanas y servicios de usuario. Ubuntu Server *headless* arranca en modo consola pura (`multi-user.target`) consumiendo aproximadamente entre 180 MB y 350 MB de RAM, dejando mayor capacidad disponible tanto para la aplicación **U guide** (Python/Flask/Gunicorn) como para el sistema anfitrión.
* **Reducción de la superficie de ataque:** Al no instalar paquetes gráficos, navegadores ni librerías multimedia innecesarias, se eliminan cientos de posibles vectores de vulnerabilidades y puertos abiertos, cumpliendo con el principio de mínimos privilegios y superficie mínima.
* **Estándar en la nube (AWS, Azure, GCP):** En infraestructura en la nube los servidores se administran exclusivamente por terminal remota (SSH) o automatización, ya que el procesamiento gráfico encarece el costo por hora de cómputo y reduce el rendimiento I/O.

### b) Generación de llaves criptográficas Ed25519 y transferencia a VirtualBox
En la terminal de la máquina anfitriona (PowerShell / Linux / macOS) se generó un par de llaves asimétricas utilizando el algoritmo moderno **Ed25519**:
```bash
ssh-keygen -t ed25519 -C "admin_uguide@ucatec"
```
Este comando genera la llave privada (`~/.ssh/id_ed25519`) y la llave pública (`~/.ssh/id_ed25519.pub`).

**Transferencia hacia la máquina virtual en VirtualBox:**
Inicialmente, con el adaptador de red en modo NAT (y reenvío de puertos configurado del puerto anfitrión `2222` al puerto invitado `22`), se transfirió la llave pública al servidor:
* **Desde Linux/macOS:**
  ```bash
  ssh-copy-id -p 2222 usuario@127.0.0.1
  ```
* **Desde Windows PowerShell:**
  ```powershell
  type $env:USERPROFILE\.ssh\id_ed25519.pub | ssh -p 2222 usuario@127.0.0.1 "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
  ```

### c) Configuración del demonio SSH, directivas críticas y validación
* **Ruta absoluta del archivo de configuración:** `/etc/ssh/sshd_config`
* **3 directivas críticas modificadas** (descomentadas y ajustadas para bloquear contraseñas y acceso directo como `root`):
  ```text
  PermitRootLogin no
  PasswordAuthentication no
  PubkeyAuthentication yes
  ```
* **Validación de sintaxis y reinicio seguro:** Antes de reiniciar el demonio, se verifica que no existan errores de sintaxis (evitando quedar bloqueado fuera del servidor) y luego se reinicia el servicio:
  ```bash
  sudo sshd -t && sudo systemctl restart ssh
  ```

### d) Comprobación empírica del rechazo por contraseña
Desde la máquina anfitriona se forzó un intento de conexión deshabilitando explícitamente la autenticación por llave pública (`PubkeyAuthentication=no`):
```bash
ssh -o PubkeyAuthentication=no -p 2222 usuario@127.0.0.1
```
El servidor responde inmediatamente con `usuario@127.0.0.1: Permission denied (publickey).`, demostrando empíricamente que el acceso mediante contraseña está completamente desactivado.

---

## PREGUNTA 2: Almacenamiento Dinámico LVM, Particionado y Expansión en Caliente
**Tema:** Laboratorio del Día 13 (Subtema 3.1: Partición y Formateo de Unidades de Disco Duro)

### a) Conexión en caliente (Hot-Plug) en VirtualBox e identificación del disco
1. En VirtualBox, con la máquina virtual encendida (o en el menú *Configuración -> Almacenamiento* si el controlador SATA tiene habilitado *Conectable en caliente*), se selecciona el controlador SATA, se pulsa **Agregar disco duro -> Crear**, se elige formato **VDI (VirtualBox Disk Image)** de tamaño **10 GB** y se conecta al puerto disponible.
2. En la terminal de Ubuntu Server se identifica el nuevo dispositivo de bloque asignado por el kernel mediante:
   ```bash
   lsblk
   ```
   En la salida se observa el disco principal `sda` y el nuevo bloque sin particiones **`sdb`** de `10G` (`/dev/sdb`).

### b) Construcción de la arquitectura LVM paso a paso
Se ejecutó la siguiente secuencia cronológica como superusuario (`sudo`):
```bash
# 1. Inicializar el disco físico /dev/sdb como Volumen Físico (PV)
sudo pvcreate /dev/sdb

# 2. Crear el Grupo de Volúmenes (VG) llamado vg_datos
sudo vgcreate vg_datos /dev/sdb

# 3. Crear el Volumen Lógico (LV) inicial de 5 GB llamado lv_startup
sudo lvcreate -L 5G -n lv_startup vg_datos
```

### c) Formateo en ext4 y montaje en `/mnt/datos_empresa`
```bash
# Formatear el volumen lógico con el sistema de archivos ext4
sudo mkfs.ext4 /dev/vg_datos/lv_startup

# Crear el punto de montaje y montar el volumen
sudo mkdir -p /mnt/datos_empresa
sudo mount /dev/vg_datos/lv_startup /mnt/datos_empresa
```
*(Posteriormente, se desplegó el código de **U guide** dentro de `/mnt/datos_empresa/uguide` para alojar `app.py`, la base de datos SQLite `uguide.db` y `static/uploads/`).*

### d) Expansión en caliente (+3 GB) y verificación
* **Instrucción atómica de una sola línea:** La bandera `-r` (`--resizefs`) instruye a `lvextend` a redimensionar simultáneamente el volumen lógico y el sistema de archivos `ext4` en caliente, sin desmontar `/mnt/datos_empresa` ni detener la aplicación:
  ```bash
  sudo lvextend -L +3G -r /dev/vg_datos/lv_startup
  ```
* **Verificación del cambio:**
  ```bash
  df -h /mnt/datos_empresa
  ```
  La salida muestra que el tamaño total de `/dev/mapper/vg_datos-lv_startup` pasó de `4.9G` a **`7.9G`** disponibles en tiempo real sin interrupción del servicio.

---

## PREGUNTA 3: Creación de Servicios Daemonizados y Resiliencia con Systemd
**Tema:** Laboratorio del Día 14 (Subtema 3.3: Configuración de Servicios y Procesos en Segundo Plano)

### a) Señal SIGHUP y riesgos de ejecutar `python3 app.py` en SSH
* **¿Qué es `SIGHUP`?** Es la señal *Signal Hang Up* (señal de colgado, código `1`) que el kernel Linux envía automáticamente a todos los procesos hijos asociados a una pseudo-terminal (`pts`) cuando la sesión SSH se cierra, pierde conexión o caduca.
* **Por qué es mala práctica en producción:** Si se ejecuta `python3 app.py` directamente en una terminal SSH interactiva, al cerrar la ventana o perder Wi-Fi el proceso recibe `SIGHUP` y muere de inmediato, dejando caída la plataforma **U guide**. Tampoco ofrece reinicio automático ante errores ni arranque tras un reinicio del servidor.

### b) Archivo de unidad Systemd (`/etc/systemd/system/uguide.service`)
Se creó el archivo `/etc/systemd/system/uguide.service` configurando el entorno de producción de **U guide** (usando `gunicorn` en el puerto `5001` definido en `app.py` y `Procfile`):

```ini
[Unit]
Description=Plataforma Web U guide - Turismo en Bolivia (Flask/Gunicorn)
After=network.target local-fs.target

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=/mnt/datos_empresa/uguide
ExecStart=/mnt/datos_empresa/uguide/venv/bin/gunicorn -w 2 -b 0.0.0.0:5001 app:app
Restart=always
RestartSec=3s

[Install]
WantedBy=multi-user.target
```

**Significado de las directivas clave:**
* **`ExecStart`:** Ruta absoluta del binario ejecutable y argumentos que inician la aplicación web **U guide** en el puerto `5001`.
* **`User`:** Usuario sin privilegios de `root` bajo el cual corre el proceso, aislando permisos por seguridad.
* **`Restart=always`:** Ordena a Systemd relanzar el servicio sin importar si finalizó por un error, una señal externa o una salida inesperada.
* **`RestartSec=3s`:** Tiempo de espera de 3 segundos antes de ejecutar el reinicio automático, evitando bucles de consumo excesivo de CPU.

### c) Comandos de activación y gestión en `systemctl`
```bash
# 1. Recargar la configuración de unidades de Systemd en memoria
sudo systemctl daemon-reload

# 2. Habilitar el arranque automático al encender el servidor
sudo systemctl enable uguide.service

# 3. Iniciar el servicio inmediatamente
sudo systemctl start uguide.service
```

### d) Prueba de choque (*Crash Test*) y verificación de resiliencia
1. **Identificación del PID y terminación forzosa (`SIGKILL`):**
   ```bash
   # Obtener el PID actual
   systemctl status uguide.service
   # Matar forzosamente el proceso principal con señal -9 (SIGKILL)
   sudo kill -9 <PID_ACTUAL>
   ```
2. **Verificación tras 3 segundos:**
   ```bash
   sudo systemctl status uguide.service
   # O mediante los registros del diario del sistema:
   sudo journalctl -u uguide.service -n 15 --no-pager
   ```
   En la salida de `journalctl` se evidencia el registro `Main process exited, code=killed, status=9/KILL`, seguido 3 segundos después por `Scheduled restart job, restart counter is at 1` y `Started uguide.service` asignándole un **nuevo PID** activo.

---

## PREGUNTA 4: Automatización Desatendida de Respaldos con Crontab y Almacenamiento LVM
**Tema:** Laboratorio del Día 14 (Subtema 3.3: Automatización de Tareas del Servidor)

### a) Script Bash de respaldo (`/usr/local/bin/backup_startup.sh`)
El script respalda tanto el código fuente de **U guide** como la base de datos SQLite (`uguide.db`) y las fotografías cargadas por los guías (`static/uploads/`):

```bash
#!/bin/bash
# Script de respaldo automático para U guide

ORIGEN="/mnt/datos_empresa/uguide"
DESTINO="/mnt/datos_empresa/backups"
FECHA=$(date +"%Y-%m-%d_%H-%M-%S")
ARCHIVO="backup_uguide_${FECHA}.tar.gz"

# Asegurar que el directorio de respaldos exista
mkdir -p "$DESTINO"

# Empaquetar y comprimir los datos excluyendo el entorno virtual
tar --exclude="venv" -czf "${DESTINO}/${ARCHIVO}" -C "/mnt/datos_empresa" "uguide"

# Rotación: eliminar respaldos con más de 7 días de antigüedad
find "$DESTINO" -type f -name "backup_uguide_*.tar.gz" -mtime +7 -delete
```

### b) Explicación de la rotación automática con `find`
La instrucción `find "$DESTINO" -type f -name "backup_uguide_*.tar.gz" -mtime +7 -delete` escanea el directorio `/mnt/datos_empresa/backups` buscando únicamente archivos regulares (`-type f`) cuyo patrón coincida con `backup_uguide_*.tar.gz` y cuya fecha de última modificación sea estrictamente superior a 7 días (`-mtime +7`), borrándolos directamente (`-delete`). Esto mantiene una ventana móvil de 7 días de copias de seguridad y evita que el volumen lógico LVM se llene y colapse la aplicación.

### c) Regla mnemotécnica de Cron y programación cada 2 horas
Los 5 campos de tiempo de `crontab` siguen el orden:
```text
┌───────────── Minuto (0 - 59)
│ ┌───────────── Hora (0 - 23)
│ │ ┌───────────── Día del mes (1 - 31)
│ │ │ ┌───────────── Mes (1 - 12)
│ │ │ │ ┌───────────── Día de la semana (0 - 7, donde 0 y 7 = Domingo)
│ │ │ │ │
* * * * *  comando_a_ejecutar
```
Para ejecutar el respaldo automáticamente **cada 2 horas** (al minuto 0 de las horas pares: 00:00, 02:00, 04:00, etc.), se agregó la siguiente línea mediante `sudo crontab -e`:
```cron
0 */2 * * * /usr/local/bin/backup_startup.sh
```

### d) Permisos de ejecución y verificación de los archivos generados
* **Por qué es indispensable `chmod +x`:** En Linux, los archivos recién creados tienen permisos de lectura y escritura (`644`), pero carecen del bit de ejecución (`x`). Sin `sudo chmod +x /usr/local/bin/backup_startup.sh`, el demonio `cron` rechazaría la ejecución con el error `Permission denied`.
* **Comprobación de generación efectiva:**
  ```bash
  # Ejecución manual de prueba y verificación en el volumen LVM
  sudo /usr/local/bin/backup_startup.sh
  ls -lh /mnt/datos_empresa/backups/
  ```
  El listado confirma la creación del archivo comprimido (por ejemplo, `backup_uguide_2026-12-06_21-50-00.tar.gz`) junto con su tamaño y permisos.

---

## PREGUNTA 5: Conectividad en Modo Puente (Netplan), Persistencia en fstab y Cortafuegos UFW
**Tema:** Laboratorio del Día 15 (Subtemas 3.3 y 3.5: Redes, Conectividad y Cortafuegos)

### a) Cambio a Adaptador Puente (Bridged) y configuración YAML de Netplan
1. **Cambio en VirtualBox:** En *Configuración -> Red -> Adaptador 1*, se cambió el modo de conexión de **NAT** a **Adaptador Puente (Bridged Adapter)** seleccionando la interfaz física de red (Wi-Fi o Ethernet) de la laptop. De este modo, el servidor Ubuntu obtiene una dirección IP real dentro de la misma subred LAN de la universidad, permitiendo que otros equipos accedan directamente a él.
2. **Archivo `/etc/netplan/01-netcfg.yaml`** (aplicado luego con `sudo netplan apply`):
   ```yaml
   network:
     version: 2
     renderer: networkd
     ethernets:
       enp0s3:
         dhcp4: no
         addresses:
           - 192.168.1.50/24
         routes:
           - to: default
             via: 192.168.1.1
         nameservers:
           addresses:
             - 8.8.8.8
             - 1.1.1.1
   ```
   *(Nota: Si la subred asignada por el laboratorio de UCATEC usa otro segmento, como `172.16.x.x` o `10.x.x.x`, se reemplaza la IP, máscara y gateway `via` por los valores correspondientes de esa red).*

### b) Persistencia en `/etc/fstab`, uso de UUID y comando preventivo
1. **Obtención del UUID:**
   ```bash
   sudo blkid /dev/vg_datos/lv_startup
   ```
2. **Línea exacta agregada en `/etc/fstab`:**
   ```text
   UUID=a1b2c3d4-e5f6-7890-abcd-ef1234567890  /mnt/datos_empresa  ext4  defaults  0  2
   ```
   *(Reemplazando el valor de `UUID=` por el identificador exacto devuelto por `blkid`).*
3. **Justificación técnica del UUID:** Los nombres de dispositivo del kernel (`/dev/sdb`, `/dev/sdc`) se asignan dinámicamente según el orden en que el controlador detecta los discos al arrancar; si se agrega o retira otro disco virtual, `/dev/sdb` podría cambiar de letra y montar un disco equivocado. El **UUID** es un identificador único grabado en los metadatos del sistema de archivos `ext4`, garantizando que siempre se monte el volumen exacto.
4. **Comando de seguridad ANTES de reiniciar:**
   ```bash
   sudo mount -a
   ```
   Este comando lee `/etc/fstab` e intenta montar todos los sistemas de archivos declarados en caliente; si hay algún error de sintaxis o UUID incorrecto, lo reporta en consola antes de reiniciar, evitando que el servidor caiga en *Emergency Mode* durante el arranque.

### c) La Regla de Oro de UFW y comandos de configuración
* **La Regla de Oro de UFW:** **Siempre permitir el tráfico SSH (puerto 22/tcp) ANTES de habilitar el cortafuegos (`ufw enable`)**. Si se activa primero la política de denegación por defecto sin haber autorizado el puerto 22, la sesión SSH actual se cortará de inmediato y el administrador quedará bloqueado fuera del servidor remoto.
* **Puertos habilitados:**
  * `22/tcp` (Administración remota SSH).
  * `80/tcp` (Tráfico Web HTTP estándar / proxy inverso).
  * `5001/tcp` (Puerto del servidor Flask/Gunicorn donde escucha la aplicación **U guide**).
* **Secuencia de comandos ejecutados:**
  ```bash
  # 1. Fijar políticas de Denegación por Defecto para tráfico entrante
  sudo ufw default deny incoming
  sudo ufw default allow outgoing

  # 2. Regla de Oro: habilitar SSH primero, luego Web y el puerto de U guide
  sudo ufw allow 22/tcp
  sudo ufw allow 80/tcp
  sudo ufw allow 5001/tcp

  # 3. Activar el cortafuegos y verificar estado
  sudo ufw enable
  sudo ufw status verbose
  ```

### d) Comprobación de acceso en red LAN y bloqueo de puertos no autorizados
1. **Acceso permitido desde otro equipo en la red LAN:** Desde el navegador web (o con `curl`) de la computadora anfitriona o de otro compañero conectado a la misma red se accede a `http://192.168.1.50:5001/`, cargando correctamente la portada de **U guide**, el listado de destinos (Uyuni, La Paz, Titicaca, Sucre, Cochabamba, Madidi) y el registro de guías.
2. **Bloqueo silencioso de puertos no autorizados:** Desde el equipo cliente se intentó conectar a un puerto cerrado (por ejemplo, el puerto `8080` o `3306`) mediante `nmap -p 22,5001,8080 192.168.1.50` o `nc -zv -w 3 192.168.1.50 8080`. Mientras los puertos `22` y `5001` responden como `open`, el puerto `8080` figura como **`filtered`** (expira por *timeout* sin enviar respuesta `RST`), confirmando que UFW descarta silenciosamente (`DROP`) los paquetes no autorizados.