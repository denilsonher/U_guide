# U guide

Plataforma web para conectar turistas con guías locales independientes en Bolivia.

## Qué incluye

- **Portada rediseñada**: hero con fondo panorámico, buscador por destino, estadísticas y animaciones suaves.
- **Destinos turísticos con imágenes**: Salar de Uyuni, La Paz, Lago Titicaca, Sucre, Cochabamba y Madidi. Al tocar un destino se filtran los guías de esa zona.
- **Guías**: tarjetas con banner del destino, calificación, idiomas, botón de WhatsApp, y filtros por texto, destino, idioma y orden (calificación / precio / recientes).
- **Reservas**: fecha mínima = hoy, total estimado en vivo, código de reserva (`UG-0001`) y ventana de confirmación con enlace a WhatsApp.
- **Panel de reservas**: contadores (total, pendientes, confirmadas, ingresos), búsqueda, filtro por estado, aceptar / rechazar / reabrir / eliminar y **exportar a CSV**.
- **Registro de guías**: vista previa de foto (se reduce automáticamente), contador de caracteres y validaciones.
- **Seguridad**: todo el texto escrito por usuarios se escapa antes de mostrarse (evita inyección de HTML).
- Diseño responsive (menú hamburguesa en móvil).

## Uso directo en GitHub Pages
Este repositorio incluye `index.html`, `registro_guia.html` y `static/` en la raíz para funcionar directamente desde GitHub Pages (`https://denilsonher.github.io/U_guide/`). Los datos se guardan en el navegador (`localStorage`); los datos de la versión anterior se conservan automáticamente.

## Uso local con Python / Flask
```bash
pip install -r requirements.txt
python app.py
```
Abrir `http://127.0.0.1:5001/`. Los datos se guardan en `uguide.db` (SQLite). Para activar el modo depuración: `FLASK_DEBUG=1 python app.py`.

## Despliegue en servidor Linux (SIS222)
La carpeta `deploy/` contiene todo lo del informe técnico de laboratorio (`docs/informe_tecnico_SIS222.md`): hardening SSH, LVM, servicio systemd con Gunicorn (puerto 5001), respaldos con cron, Netplan, fstab y UFW. Ver `deploy/README.md` para el orden de ejecución. Endpoint de salud: `/health`.

## Cambiar las ilustraciones por fotos reales
Las imágenes de `static/img/destinos/` son ilustraciones vectoriales (`.svg`). Para usar fotos:
1. Copia tus fotos (por ejemplo `uyuni.jpg`) a `static/img/destinos/`.
2. Cambia la ruta `img` del destino en `static/js/store.js` (versión GitHub Pages) y en la lista `DESTINOS` de `app.py` (versión Flask).
3. El fondo del hero es `static/img/destinos/hero.svg` (se referencia en `static/css/styles.css`, clase `.hero`).

## Estructura
```
index.html, registro_guia.html   -> versión estática (GitHub Pages)
templates/                       -> versión Flask (base.html, index.html, registro_guia.html)
static/css/styles.css            -> estilos compartidos
static/js/store.js, ui.js        -> datos locales y utilidades (versión estática)
static/img/                      -> logo e imágenes de destinos
app.py                           -> servidor Flask + SQLite
deploy/                          -> systemd, cron, netplan y scripts de despliegue
docs/                            -> informe técnico de laboratorio SIS222
```
