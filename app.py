import csv
import io
import os
import re
import sqlite3
import unicodedata
from datetime import datetime, date

from flask import Flask, render_template, request, redirect, url_for, Response
from werkzeug.utils import secure_filename

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'uguide.db')

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join(BASE_DIR, 'static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
ESTADOS = ('Pendiente', 'Confirmada', 'Rechazada')

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Destinos turísticos mostrados en la portada.
# Para usar fotos reales: reemplaza el archivo en static/img/destinos/ o cambia "img".
DESTINOS = [
    {'nombre': 'Salar de Uyuni', 'ciudad': 'Uyuni', 'img': 'img/destinos/uyuni.svg',
     'texto': 'El espejo de sal más grande del mundo', 'badge': 'Potosí'},
    {'nombre': 'La Paz', 'ciudad': 'La Paz', 'img': 'img/destinos/lapaz.svg',
     'texto': 'Teleférico, Illimani y mercados andinos', 'badge': 'La Paz'},
    {'nombre': 'Lago Titicaca', 'ciudad': 'Copacabana', 'img': 'img/destinos/titicaca.svg',
     'texto': 'Isla del Sol y cultura aymara', 'badge': 'La Paz'},
    {'nombre': 'Sucre', 'ciudad': 'Sucre', 'img': 'img/destinos/sucre.svg',
     'texto': 'La Ciudad Blanca, patrimonio de la humanidad', 'badge': 'Chuquisaca'},
    {'nombre': 'Cochabamba', 'ciudad': 'Cochabamba', 'img': 'img/destinos/cochabamba.svg',
     'texto': 'Cristo de la Concordia y gastronomía', 'badge': 'Cochabamba'},
    {'nombre': 'Madidi y Pampas', 'ciudad': 'Rurrenabaque', 'img': 'img/destinos/madidi.svg',
     'texto': 'Selva amazónica y vida silvestre', 'badge': 'Beni'},
]

MENSAJES = {
    'guia_registrado': ('ok', '¡Tu perfil de guía independiente ya está publicado en U guide!'),
    'reserva_creada': ('ok', '¡Solicitud registrada! Guarda tu código de reserva.'),
    'resena_agregada': ('ok', '¡Gracias por tu calificación y reseña en U guide!'),
    'fecha_invalida': ('error', 'La fecha del recorrido no puede ser anterior a hoy.'),
    'datos_invalidos': ('error', 'Revisa los datos del formulario: faltan campos obligatorios.'),
}


# ---------------------------------------------------------------- utilidades
def normalizar(texto):
    texto = unicodedata.normalize('NFD', str(texto or '').lower())
    return ''.join(c for c in texto if unicodedata.category(c) != 'Mn').strip()


def destino_de_ciudad(ciudad):
    c = normalizar(ciudad)
    return next((d for d in DESTINOS if normalizar(d['ciudad']) == c), None)


def to_float(valor, default=None):
    try:
        return float(str(valor).replace(',', '.'))
    except (TypeError, ValueError):
        return default


def to_int(valor, default, minimo, maximo):
    try:
        return max(minimo, min(maximo, int(valor)))
    except (TypeError, ValueError):
        return default


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def ahora():
    return datetime.now().strftime('%Y-%m-%d %H:%M')


@app.template_filter('bs')
def filtro_bs(valor):
    return f"Bs. {float(valor or 0):.2f}"


@app.template_filter('codigo')
def filtro_codigo(id_):
    return f"UG-{int(id_):04d}"


@app.template_filter('fecha')
def filtro_fecha(valor):
    try:
        return datetime.strptime(str(valor)[:10], '%Y-%m-%d').strftime('%d/%m/%Y')
    except ValueError:
        return valor


@app.template_filter('iniciales')
def filtro_iniciales(nombre):
    partes = str(nombre or '?').split()
    return (partes[0][0] + (partes[1][0] if len(partes) > 1 else '')).upper()


@app.template_filter('color_para')
def filtro_color(nombre):
    colores = ['#0f4c5c', '#1b6b7e', '#e07a5f', '#7c5cbf', '#2f855a', '#c05621', '#2b6cb0']
    h = 0
    for ch in str(nombre):
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return colores[h % len(colores)]


@app.template_filter('lista_idiomas')
def filtro_idiomas(texto):
    return [i.strip() for i in str(texto or '').split(',') if i.strip()]


@app.template_filter('wa')
def filtro_wa(telefono):
    return re.sub(r'\D', '', str(telefono or ''))


def get_db_connection():
    conn = sqlite3.connect(DB_PATH, timeout=30)
    conn.row_factory = sqlite3.Row
    return conn


# ------------------------------------------------------------- base de datos
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS guias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            ciudad TEXT NOT NULL,
            idiomas TEXT NOT NULL,
            especialidad TEXT NOT NULL,
            tarifa_hora REAL NOT NULL,
            tarifa_tour REAL NOT NULL DEFAULT 220.0,
            whatsapp TEXT NOT NULL,
            bio TEXT NOT NULL,
            foto TEXT,
            fecha_registro TEXT NOT NULL
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS reservas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guia_id INTEGER NOT NULL,
            turista_nombre TEXT NOT NULL,
            turista_email TEXT NOT NULL,
            turista_telefono TEXT NOT NULL,
            fecha_tour TEXT NOT NULL,
            modalidad TEXT NOT NULL DEFAULT 'por_hora',
            horas INTEGER NOT NULL,
            personas INTEGER NOT NULL,
            punto_encuentro TEXT NOT NULL,
            notas TEXT,
            total_estimado REAL NOT NULL,
            estado TEXT DEFAULT 'Pendiente',
            creado_en TEXT NOT NULL,
            FOREIGN KEY (guia_id) REFERENCES guias (id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS resenas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guia_id INTEGER NOT NULL,
            autor TEXT NOT NULL,
            calificacion INTEGER NOT NULL,
            comentario TEXT NOT NULL,
            creado_en TEXT NOT NULL,
            FOREIGN KEY (guia_id) REFERENCES guias (id)
        )
    ''')

    conn.commit()
    # BEGIN IMMEDIATE bloquea la escritura: si dos workers de gunicorn arrancan a la vez,
    # el segundo espera y ya encuentra los datos de ejemplo (evita guías duplicados).
    cursor.execute('BEGIN IMMEDIATE')
    if cursor.execute('SELECT COUNT(*) FROM guias').fetchone()[0] == 0:
        t = ahora()
        guias_demo = [
            ("Lucía Mamani", "Cochabamba", "Español, Quechua, Inglés", "Gastronomía y Mercados Tradicionales",
             85.0, 240.0, "+591 70000001",
             "Apasionada por la cocina cochabambina, chicherías tradicionales y rutas por mercados locales.", "", t),
            ("Mateo Villarroel", "La Paz", "Español, Inglés, Francés", "Historia Urbana, Miradores y Teleférico",
             110.0, 300.0, "+591 70000002",
             "Guía independiente enfocado en arquitectura paceña, historia andina y recorridos a pie.", "", t),
            ("Valeria Siles", "Sucre", "Español, Inglés", "Patrimonio Colonial y Rutas Culturales",
             90.0, 250.0, "+591 70000003",
             "Recorridos tranquilos por casas históricas, plazas y cafés de especialidad en el centro histórico.", "", t),
            ("Rodrigo Choque", "Uyuni", "Español, Inglés, Quechua", "Salar de Uyuni y Fotografía de Amanecer",
             120.0, 340.0, "+591 70000004",
             "Conductor y guía del salar desde hace 10 años. Te llevo a los mejores puntos para fotografiar el efecto espejo.", "", t),
            ("Camila Quispe", "Copacabana", "Español, Inglés, Aymara", "Isla del Sol y Cultura Aymara",
             95.0, 270.0, "+591 70000005",
             "Nacida a orillas del Titicaca. Caminatas por la Isla del Sol, ceremonias andinas y gastronomía lacustre.", "", t),
            ("Andrés Roca", "Rurrenabaque", "Español, Inglés, Alemán", "Selva, Pampas y Vida Silvestre",
             105.0, 320.0, "+591 70000006",
             "Biólogo y guía de naturaleza. Observación de aves, delfines rosados y caimanes en las pampas del Yacuma.", "", t),
        ]
        cursor.executemany('''
            INSERT INTO guias (nombre, ciudad, idiomas, especialidad, tarifa_hora, tarifa_tour,
                               whatsapp, bio, foto, fecha_registro)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', guias_demo)
        conn.commit()

        ids = [r['id'] for r in conn.execute('SELECT id FROM guias ORDER BY id ASC').fetchall()]
        resenas_demo = [
            (ids[0], "Carlos Andrade", 5, "Excelente recorrido gastronómico por La Cancha y Quillacollo, muy atenta y conocedora."),
            (ids[1], "Sophie Laurent", 5, "Mateo conoce cada rincón de La Paz. El teleférico al atardecer fue inolvidable."),
            (ids[3], "Daniel Ortiz", 4, "El amanecer en el salar es de otro mundo. Rodrigo sabe dónde sacar las mejores fotos."),
            (ids[2], "Valentina Rojas", 5, "Un paseo muy tranquilo por el centro histórico, con muchísima historia bien contada."),
        ]
        cursor.executemany('''
            INSERT INTO resenas (guia_id, autor, calificacion, comentario, creado_en)
            VALUES (?, ?, ?, ?, ?)
        ''', [(*r, t) for r in resenas_demo])

    conn.commit()
    conn.close()


# Se ejecuta también bajo gunicorn (Procfile), no solo con "python app.py"
init_db()


# --------------------------------------------------------------------- rutas
@app.route('/health')
def health():
    """Chequeo de salud para monitoreo / pruebas de despliegue (systemd, curl, nmap)."""
    try:
        conn = get_db_connection()
        conn.execute('SELECT 1 FROM guias LIMIT 1').fetchone()
        conn.close()
        return {'status': 'ok', 'app': 'U guide'}
    except sqlite3.Error as e:
        return {'status': 'error', 'detalle': str(e)}, 500


@app.route('/')
def index():
    f_ciudad = request.args.get('ciudad', '').strip()
    f_q = request.args.get('q', '').strip()
    f_idioma = request.args.get('idioma', '').strip()
    orden = request.args.get('orden', 'rating')
    msg = request.args.get('msg', '')
    codigo = request.args.get('codigo', '')

    conn = get_db_connection()
    todas = [dict(g) for g in conn.execute('SELECT * FROM guias ORDER BY id DESC').fetchall()]
    resenas = [dict(r) for r in conn.execute('''
        SELECT r.*, g.nombre AS guia_nombre
        FROM resenas r JOIN guias g ON r.guia_id = g.id
        ORDER BY r.id DESC
    ''').fetchall()]
    conn.close()

    por_guia = {}
    for r in resenas:
        por_guia.setdefault(r['guia_id'], []).append(r)

    for g in todas:
        lista = por_guia.get(g['id'], [])
        g['total_resenas'] = len(lista)
        g['promedio_rating'] = round(sum(x['calificacion'] for x in lista) / len(lista), 1) if lista else None
        dest = destino_de_ciudad(g['ciudad'])
        g['banner'] = dest['img'] if dest else None

    ciudades = sorted({g['ciudad'] for g in todas}, key=normalizar)
    idiomas = sorted({i.strip() for g in todas for i in g['idiomas'].split(',') if i.strip()}, key=normalizar)

    guias = todas
    if f_ciudad:
        guias = [g for g in guias if normalizar(g['ciudad']) == normalizar(f_ciudad)]
    if f_idioma:
        guias = [g for g in guias if normalizar(f_idioma) in normalizar(g['idiomas'])]
    if f_q:
        q = normalizar(f_q)
        guias = [g for g in guias if q in normalizar(f"{g['nombre']} {g['especialidad']} {g['bio']} {g['ciudad']}")]

    if orden == 'precio_asc':
        guias.sort(key=lambda g: g['tarifa_hora'])
    elif orden == 'precio_desc':
        guias.sort(key=lambda g: -g['tarifa_hora'])
    elif orden == 'nuevos':
        guias.sort(key=lambda g: -g['id'])
    else:
        orden = 'rating'
        guias.sort(key=lambda g: (-(g['promedio_rating'] or -1), -g['total_resenas']))

    conteo = {normalizar(c): sum(1 for g in todas if normalizar(g['ciudad']) == normalizar(c)) for c in ciudades}
    destinos = [dict(d, total=conteo.get(normalizar(d['ciudad']), 0)) for d in DESTINOS]

    stats = {
        'guias': len(todas),
        'ciudades': len(ciudades),
        'rating': round(sum(r['calificacion'] for r in resenas) / len(resenas), 1) if resenas else None,
    }
    tipo_msg, texto_msg = MENSAJES.get(msg, (None, None))

    return render_template(
        'index.html',
        guias=guias, todas=todas, resenas=resenas, destinos=destinos, ciudades=ciudades, idiomas=idiomas,
        stats=stats, f_ciudad=f_ciudad, f_q=f_q, f_idioma=f_idioma, orden=orden,
        hoy=date.today().isoformat(), mensaje=texto_msg, tipo_msg=tipo_msg, codigo=codigo
    )


@app.route('/registro-guia', methods=['GET', 'POST'])
def registro_guia():
    error = None
    form = {}

    if request.method == 'POST':
        form = request.form
        nombre = form.get('nombre', '').strip()
        ciudad = form.get('ciudad', '').strip()
        idiomas = form.get('idiomas', '').strip()
        especialidad = form.get('especialidad', '').strip()
        tarifa_hora = to_float(form.get('tarifa_hora'))
        tarifa_tour = to_float(form.get('tarifa_tour')) if form.get('tarifa_tour', '').strip() else None
        whatsapp = form.get('whatsapp', '').strip()
        bio = form.get('bio', '').strip()

        if not all([nombre, ciudad, idiomas, especialidad, whatsapp, bio]) or not tarifa_hora or tarifa_hora <= 0:
            error = 'Completa todos los campos obligatorios y una tarifa por hora válida.'
        elif tarifa_tour is not None and tarifa_tour <= 0:
            error = 'La tarifa de tour completo debe ser mayor a cero.'
        elif len(bio) < 20:
            error = 'La descripción debe tener al menos 20 caracteres.'
        else:
            if tarifa_tour is None:
                tarifa_tour = round(tarifa_hora * 4, 2)

            foto_path = ""
            file = request.files.get('foto')
            if file and file.filename and allowed_file(file.filename):
                filename = f"guia_{int(datetime.now().timestamp())}_" + secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                foto_path = f"uploads/{filename}"

            conn = get_db_connection()
            conn.execute('''
                INSERT INTO guias (nombre, ciudad, idiomas, especialidad, tarifa_hora, tarifa_tour,
                                   whatsapp, bio, foto, fecha_registro)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (nombre, ciudad, idiomas, especialidad, tarifa_hora, tarifa_tour,
                  whatsapp, bio, foto_path, ahora()))
            conn.commit()
            conn.close()
            return redirect(url_for('index', msg='guia_registrado'))

    f_estado = request.args.get('estado', '').strip()
    f_q = request.args.get('q', '').strip()

    conn = get_db_connection()
    todas = [dict(r) for r in conn.execute('''
        SELECT r.*, g.nombre AS guia_nombre, g.ciudad AS guia_ciudad
        FROM reservas r JOIN guias g ON r.guia_id = g.id
        ORDER BY r.id DESC
    ''').fetchall()]
    ciudades = [r['ciudad'] for r in conn.execute('SELECT DISTINCT ciudad FROM guias').fetchall()]
    conn.close()

    stats = {
        'total': len(todas),
        'pendientes': sum(1 for r in todas if r['estado'] == 'Pendiente'),
        'confirmadas': sum(1 for r in todas if r['estado'] == 'Confirmada'),
        'ingresos': sum(r['total_estimado'] for r in todas if r['estado'] == 'Confirmada'),
    }

    reservas = todas
    if f_estado in ESTADOS:
        reservas = [r for r in reservas if r['estado'] == f_estado]
    if f_q:
        q = normalizar(f_q)
        reservas = [r for r in reservas if q in normalizar(
            f"{r['turista_nombre']} {r['guia_nombre']} UG-{r['id']:04d} {r['punto_encuentro']}")]

    sugeridas = sorted({d['ciudad'] for d in DESTINOS} | set(ciudades), key=normalizar)
    return render_template('registro_guia.html', reservas=reservas, stats=stats, error=error, form=form,
                           f_estado=f_estado, f_q=f_q, estados=ESTADOS, sugeridas=sugeridas)


@app.route('/reserva/<int:reserva_id>/estado', methods=['POST'])
def cambiar_estado_reserva(reserva_id):
    nuevo_estado = request.form.get('estado', 'Pendiente')
    if nuevo_estado not in ESTADOS:
        nuevo_estado = 'Pendiente'

    conn = get_db_connection()
    conn.execute('UPDATE reservas SET estado = ? WHERE id = ?', (nuevo_estado, reserva_id))
    conn.commit()
    conn.close()
    return redirect(url_for('registro_guia', _anchor='reservas'))


@app.route('/reserva/<int:reserva_id>/eliminar', methods=['POST'])
def eliminar_reserva(reserva_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM reservas WHERE id = ?', (reserva_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('registro_guia', _anchor='reservas'))


@app.route('/reservas.csv')
def exportar_reservas():
    conn = get_db_connection()
    filas = conn.execute('''
        SELECT r.*, g.nombre AS guia_nombre, g.ciudad AS guia_ciudad
        FROM reservas r JOIN guias g ON r.guia_id = g.id
        ORDER BY r.id DESC
    ''').fetchall()
    conn.close()

    salida = io.StringIO()
    w = csv.writer(salida)
    w.writerow(['Codigo', 'Guia', 'Ciudad', 'Turista', 'Email', 'Telefono', 'Fecha', 'Modalidad',
                'Horas', 'Personas', 'Punto de encuentro', 'Total (Bs)', 'Estado'])
    for r in filas:
        w.writerow([f"UG-{r['id']:04d}", r['guia_nombre'], r['guia_ciudad'], r['turista_nombre'],
                    r['turista_email'], r['turista_telefono'], r['fecha_tour'], r['modalidad'],
                    r['horas'], r['personas'], r['punto_encuentro'], f"{r['total_estimado']:.2f}", r['estado']])
    return Response('\ufeff' + salida.getvalue(), mimetype='text/csv; charset=utf-8',
                    headers={'Content-Disposition': 'attachment; filename=reservas_uguide.csv'})


@app.route('/contratar', methods=['POST'])
def contratar():
    guia_id = to_int(request.form.get('guia_id'), 0, 0, 10**9)
    turista_nombre = request.form.get('turista_nombre', '').strip()
    turista_email = request.form.get('turista_email', '').strip()
    turista_telefono = request.form.get('turista_telefono', '').strip()
    fecha_tour = request.form.get('fecha_tour', '').strip()
    modalidad = request.form.get('modalidad', 'por_hora')
    horas = to_int(request.form.get('horas'), 1, 1, 12)
    personas = to_int(request.form.get('personas'), 1, 1, 30)
    punto_encuentro = request.form.get('punto_encuentro', '').strip()
    notas = request.form.get('notas', '').strip()

    if not all([turista_nombre, turista_email, turista_telefono, punto_encuentro]):
        return redirect(url_for('index', msg='datos_invalidos', _anchor='aviso'))
    try:
        if datetime.strptime(fecha_tour, '%Y-%m-%d').date() < date.today():
            return redirect(url_for('index', msg='fecha_invalida', _anchor='aviso'))
    except ValueError:
        return redirect(url_for('index', msg='datos_invalidos', _anchor='aviso'))

    conn = get_db_connection()
    guia = conn.execute('SELECT * FROM guias WHERE id = ?', (guia_id,)).fetchone()
    if not guia:
        conn.close()
        return redirect(url_for('index'))

    if modalidad == 'tour_completo':
        total_estimado = round(float(guia['tarifa_tour']), 2)
    else:
        modalidad = 'por_hora'
        total_estimado = round(float(guia['tarifa_hora']) * horas, 2)

    cur = conn.execute('''
        INSERT INTO reservas (guia_id, turista_nombre, turista_email, turista_telefono,
                              fecha_tour, modalidad, horas, personas, punto_encuentro, notas,
                              total_estimado, creado_en)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (guia_id, turista_nombre, turista_email, turista_telefono, fecha_tour, modalidad,
          horas, personas, punto_encuentro, notas, total_estimado, ahora()))
    nuevo_id = cur.lastrowid
    conn.commit()
    conn.close()

    return redirect(url_for('index', msg='reserva_creada', codigo=f"UG-{nuevo_id:04d}", _anchor='aviso'))


@app.route('/resena', methods=['POST'])
def agregar_resena():
    guia_id = to_int(request.form.get('guia_id'), 0, 0, 10**9)
    autor = request.form.get('autor', '').strip()
    calificacion = to_int(request.form.get('calificacion'), 5, 1, 5)
    comentario = request.form.get('comentario', '').strip()

    conn = get_db_connection()
    guia = conn.execute('SELECT id FROM guias WHERE id = ?', (guia_id,)).fetchone()
    if guia and autor and comentario:
        conn.execute('''
            INSERT INTO resenas (guia_id, autor, calificacion, comentario, creado_en)
            VALUES (?, ?, ?, ?, ?)
        ''', (guia_id, autor, calificacion, comentario, ahora()))
        conn.commit()
    conn.close()
    return redirect(url_for('index', msg='resena_agregada', _anchor='aviso'))


if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1', host='0.0.0.0', port=int(os.environ.get('PORT', 5001)))
