import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(os.path.join('static', 'img'), exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_db_connection():
    conn = sqlite3.connect('uguide.db')
    conn.row_factory = sqlite3.Row
    return conn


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

    cursor.execute('SELECT COUNT(*) FROM guias')
    if cursor.fetchone()[0] == 0:
        guias_demo = [
            (
                "Lucía Mamani",
                "Cochabamba",
                "Español, Quechua, Inglés",
                "Gastronomía y Mercados Tradicionales",
                85.0,
                240.0,
                "+591 70000001",
                "Apasionada por la cocina cochabambina, chicherías tradicionales y rutas por mercados locales.",
                "",
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ),
            (
                "Mateo Villarroel",
                "La Paz",
                "Español, Inglés, Francés",
                "Historia Urbana, Miradores y Teleférico",
                110.0,
                300.0,
                "+591 70000002",
                "Guía independiente enfocado en arquitectura paceña, historia andina y recorridos a pie.",
                "",
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ),
            (
                "Valeria Siles",
                "Sucre",
                "Español, Inglés",
                "Patrimonio Colonial y Rutas Culturales",
                90.0,
                250.0,
                "+591 70000003",
                "Recorridos tranquilos por casas históricas, plazas y cafés de especialidad en el centro histórico.",
                "",
                datetime.now().strftime("%Y-%m-%d %H:%M")
            )
        ]
        cursor.executemany('''
            INSERT INTO guias (
                nombre, ciudad, idiomas, especialidad, tarifa_hora, tarifa_tour,
                whatsapp, bio, foto, fecha_registro
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', guias_demo)

        conn.commit()
        primer_guia = conn.execute('SELECT id FROM guias ORDER BY id ASC LIMIT 1').fetchone()
        if primer_guia:
            cursor.execute('''
                INSERT INTO resenas (guia_id, autor, calificacion, comentario, creado_en)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                primer_guia['id'],
                "Carlos Andrade",
                5,
                "Excelente recorrido gastronómico por La Cancha y Quillacollo, muy atenta y conocedora.",
                datetime.now().strftime("%Y-%m-%d %H:%M")
            ))

    conn.commit()
    conn.close()


@app.route('/')
def index():
    ciudad_filtro = request.args.get('ciudad', '').strip()
    mensaje = request.args.get('msg', '')

    conn = get_db_connection()
    if ciudad_filtro:
        guias_rows = conn.execute(
            'SELECT * FROM guias WHERE LOWER(ciudad) LIKE ? ORDER BY id DESC',
            (f'%{ciudad_filtro.lower()}%',)
        ).fetchall()
    else:
        guias_rows = conn.execute('SELECT * FROM guias ORDER BY id DESC').fetchall()

    resenas_rows = conn.execute('''
        SELECT r.*, g.nombre AS guia_nombre
        FROM resenas r
        JOIN guias g ON r.guia_id = g.id
        ORDER BY r.id DESC
    ''').fetchall()

    resenas_por_guia = {}
    for r in resenas_rows:
        resenas_por_guia.setdefault(r['guia_id'], []).append(dict(r))

    guias = []
    for g in guias_rows:
        g_dict = dict(g)
        lista_resenas = resenas_por_guia.get(g['id'], [])
        if lista_resenas:
            promedio = round(sum(item['calificacion'] for item in lista_resenas) / len(lista_resenas), 1)
        else:
            promedio = None
        g_dict['promedio_rating'] = promedio
        g_dict['total_resenas'] = len(lista_resenas)
        g_dict['resenas'] = lista_resenas
        guias.append(g_dict)

    conn.close()

    return render_template(
        'index.html',
        guias=guias,
        resenas=resenas_rows,
        ciudad_filtro=ciudad_filtro,
        mensaje=mensaje
    )


@app.route('/registro-guia', methods=['GET', 'POST'])
def registro_guia():
    if request.method == 'POST':
        nombre = request.form.get('nombre', '').strip()
        ciudad = request.form.get('ciudad', '').strip()
        idiomas = request.form.get('idiomas', '').strip()
        especialidad = request.form.get('especialidad', '').strip()
        tarifa_hora = float(request.form.get('tarifa_hora', 0))
        tarifa_tour_raw = request.form.get('tarifa_tour', '').strip()
        tarifa_tour = float(tarifa_tour_raw) if tarifa_tour_raw else round(tarifa_hora * 4, 2)
        whatsapp = request.form.get('whatsapp', '').strip()
        bio = request.form.get('bio', '').strip()

        foto_path = ""
        if 'foto' in request.files:
            file = request.files['foto']
            if file and allowed_file(file.filename):
                filename = f"guia_{int(datetime.now().timestamp())}_" + secure_filename(file.filename)
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                foto_path = f"uploads/{filename}"

        conn = get_db_connection()
        conn.execute('''
            INSERT INTO guias (
                nombre, ciudad, idiomas, especialidad, tarifa_hora, tarifa_tour,
                whatsapp, bio, foto, fecha_registro
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            nombre, ciudad, idiomas, especialidad, tarifa_hora, tarifa_tour,
            whatsapp, bio, foto_path, datetime.now().strftime("%Y-%m-%d %H:%M")
        ))
        conn.commit()
        conn.close()
        return redirect(url_for('index', msg='guia_registrado'))

    conn = get_db_connection()
    reservas = conn.execute('''
        SELECT r.*, g.nombre AS guia_nombre, g.ciudad AS guia_ciudad
        FROM reservas r
        JOIN guias g ON r.guia_id = g.id
        ORDER BY r.id DESC
    ''').fetchall()
    conn.close()

    return render_template('registro_guia.html', reservas=reservas)


@app.route('/reserva/<int:reserva_id>/estado', methods=['POST'])
def cambiar_estado_reserva(reserva_id):
    nuevo_estado = request.form.get('estado', 'Pendiente')
    if nuevo_estado not in {'Pendiente', 'Confirmada', 'Rechazada'}:
        nuevo_estado = 'Pendiente'

    conn = get_db_connection()
    conn.execute('UPDATE reservas SET estado = ? WHERE id = ?', (nuevo_estado, reserva_id))
    conn.commit()
    conn.close()

    return redirect(url_for('registro_guia'))


@app.route('/contratar', methods=['POST'])
def contratar():
    guia_id = int(request.form.get('guia_id'))
    turista_nombre = request.form.get('turista_nombre', '').strip()
    turista_email = request.form.get('turista_email', '').strip()
    turista_telefono = request.form.get('turista_telefono', '').strip()
    fecha_tour = request.form.get('fecha_tour', '').strip()
    modalidad = request.form.get('modalidad', 'por_hora')
    horas = int(request.form.get('horas', 1))
    personas = int(request.form.get('personas', 1))
    punto_encuentro = request.form.get('punto_encuentro', '').strip()
    notas = request.form.get('notas', '').strip()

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

    conn.execute('''
        INSERT INTO reservas (
            guia_id, turista_nombre, turista_email, turista_telefono,
            fecha_tour, modalidad, horas, personas, punto_encuentro, notas,
            total_estimado, creado_en
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        guia_id, turista_nombre, turista_email, turista_telefono,
        fecha_tour, modalidad, horas, personas, punto_encuentro, notas,
        total_estimado, datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()

    return redirect(url_for('index', msg='reserva_creada'))


@app.route('/resena', methods=['POST'])
def agregar_resena():
    guia_id = int(request.form.get('guia_id'))
    autor = request.form.get('autor', '').strip()
    calificacion = int(request.form.get('calificacion', 5))
    comentario = request.form.get('comentario', '').strip()

    calificacion = max(1, min(5, calificacion))

    conn = get_db_connection()
    guia = conn.execute('SELECT id FROM guias WHERE id = ?', (guia_id,)).fetchone()
    if guia and autor and comentario:
        conn.execute('''
            INSERT INTO resenas (guia_id, autor, calificacion, comentario, creado_en)
            VALUES (?, ?, ?, ?, ?)
        ''', (guia_id, autor, calificacion, comentario, datetime.now().strftime("%Y-%m-%d %H:%M")))
        conn.commit()
    conn.close()

    return redirect(url_for('index', msg='resena_agregada'))


if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5001)