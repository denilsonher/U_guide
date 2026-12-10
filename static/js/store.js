/* ============ U guide · almacenamiento local (localStorage) ============ */
const UGuideStore = (() => {
    const KEYS = {
        GUIAS: 'uguide_guias_v2',
        RESERVAS: 'uguide_reservas_v2',
        RESENAS: 'uguide_resenas_v2'
    };
    const OLD_KEYS = {
        GUIAS: 'uguide_guias_v1',
        RESERVAS: 'uguide_reservas_v1',
        RESENAS: 'uguide_resenas_v1'
    };

    /* Destinos turísticos (para cambiar una ilustración por una foto real,
       solo reemplaza el archivo o cambia la ruta "img"). */
    const DESTINOS = [
        { id: 'uyuni', nombre: 'Salar de Uyuni', ciudad: 'Uyuni', img: 'static/img/destinos/uyuni.svg',
          texto: 'El espejo de sal más grande del mundo', badge: 'Potosí' },
        { id: 'lapaz', nombre: 'La Paz', ciudad: 'La Paz', img: 'static/img/destinos/lapaz.svg',
          texto: 'Teleférico, Illimani y mercados andinos', badge: 'La Paz' },
        { id: 'titicaca', nombre: 'Lago Titicaca', ciudad: 'Copacabana', img: 'static/img/destinos/titicaca.svg',
          texto: 'Isla del Sol y cultura aymara', badge: 'La Paz' },
        { id: 'sucre', nombre: 'Sucre', ciudad: 'Sucre', img: 'static/img/destinos/sucre.svg',
          texto: 'La Ciudad Blanca, patrimonio de la humanidad', badge: 'Chuquisaca' },
        { id: 'cochabamba', nombre: 'Cochabamba', ciudad: 'Cochabamba', img: 'static/img/destinos/cochabamba.svg',
          texto: 'Cristo de la Concordia y gastronomía', badge: 'Cochabamba' },
        { id: 'madidi', nombre: 'Madidi y Pampas', ciudad: 'Rurrenabaque', img: 'static/img/destinos/madidi.svg',
          texto: 'Selva amazónica y vida silvestre', badge: 'Beni' }
    ];

    const DEMO_GUIAS = [
        { id: 1, nombre: 'Lucía Mamani', ciudad: 'Cochabamba', idiomas: 'Español, Quechua, Inglés',
          especialidad: 'Gastronomía y Mercados Tradicionales', tarifa_hora: 85.0, tarifa_tour: 240.0,
          whatsapp: '+591 70000001', foto: '',
          bio: 'Apasionada por la cocina cochabambina, chicherías tradicionales y rutas por mercados locales.' },
        { id: 2, nombre: 'Mateo Villarroel', ciudad: 'La Paz', idiomas: 'Español, Inglés, Francés',
          especialidad: 'Historia Urbana, Miradores y Teleférico', tarifa_hora: 110.0, tarifa_tour: 300.0,
          whatsapp: '+591 70000002', foto: '',
          bio: 'Guía independiente enfocado en arquitectura paceña, historia andina y recorridos a pie.' },
        { id: 3, nombre: 'Valeria Siles', ciudad: 'Sucre', idiomas: 'Español, Inglés',
          especialidad: 'Patrimonio Colonial y Rutas Culturales', tarifa_hora: 90.0, tarifa_tour: 250.0,
          whatsapp: '+591 70000003', foto: '',
          bio: 'Recorridos tranquilos por casas históricas, plazas y cafés de especialidad en el centro histórico.' },
        { id: 4, nombre: 'Rodrigo Choque', ciudad: 'Uyuni', idiomas: 'Español, Inglés, Quechua',
          especialidad: 'Salar de Uyuni y Fotografía de Amanecer', tarifa_hora: 120.0, tarifa_tour: 340.0,
          whatsapp: '+591 70000004', foto: '',
          bio: 'Conductor y guía del salar desde hace 10 años. Te llevo a los mejores puntos para fotografiar el efecto espejo.' },
        { id: 5, nombre: 'Camila Quispe', ciudad: 'Copacabana', idiomas: 'Español, Inglés, Aymara',
          especialidad: 'Isla del Sol y Cultura Aymara', tarifa_hora: 95.0, tarifa_tour: 270.0,
          whatsapp: '+591 70000005', foto: '',
          bio: 'Nacida a orillas del Titicaca. Caminatas por la Isla del Sol, ceremonias andinas y gastronomía lacustre.' },
        { id: 6, nombre: 'Andrés Roca', ciudad: 'Rurrenabaque', idiomas: 'Español, Inglés, Alemán',
          especialidad: 'Selva, Pampas y Vida Silvestre', tarifa_hora: 105.0, tarifa_tour: 320.0,
          whatsapp: '+591 70000006', foto: '',
          bio: 'Biólogo y guía de naturaleza. Observación de aves, delfines rosados y caimanes en las pampas del Yacuma.' }
    ];

    const DEMO_RESENAS = [
        { id: 1, guia_id: 1, autor: 'Carlos Andrade', calificacion: 5,
          comentario: 'Excelente recorrido gastronómico por La Cancha y Quillacollo, muy atenta y conocedora.' },
        { id: 2, guia_id: 2, autor: 'Sophie Laurent', calificacion: 5,
          comentario: 'Mateo conoce cada rincón de La Paz. El teleférico al atardecer fue inolvidable.' },
        { id: 3, guia_id: 4, autor: 'Daniel Ortiz', calificacion: 4,
          comentario: 'El amanecer en el salar es de otro mundo. Rodrigo sabe dónde sacar las mejores fotos.' },
        { id: 4, guia_id: 3, autor: 'Valentina Rojas', calificacion: 5,
          comentario: 'Un paseo muy tranquilo por el centro histórico, con muchísima historia bien contada.' }
    ];

    /* ---- utilidades internas ---- */
    function read(key, fallback) {
        try {
            const raw = localStorage.getItem(key);
            return raw ? JSON.parse(raw) : fallback;
        } catch (e) { return fallback; }
    }
    function write(key, value) {
        try { localStorage.setItem(key, JSON.stringify(value)); return true; }
        catch (e) { console.warn('No se pudo guardar en localStorage', e); return false; }
    }
    function nextId(list) {
        return list.length ? Math.max(...list.map(x => Number(x.id))) + 1 : 1;
    }

    function init() {
        if (localStorage.getItem(KEYS.GUIAS)) return;
        // Migración desde la versión 1: se conservan los datos del usuario
        const oldGuias = read(OLD_KEYS.GUIAS, null);
        if (oldGuias) {
            const guias = [...oldGuias];
            DEMO_GUIAS.filter(d => d.id > 3).forEach(d => guias.push({ ...d, id: nextId(guias) }));
            write(KEYS.GUIAS, guias);
            write(KEYS.RESENAS, read(OLD_KEYS.RESENAS, DEMO_RESENAS));
            write(KEYS.RESERVAS, read(OLD_KEYS.RESERVAS, []));
            return;
        }
        write(KEYS.GUIAS, DEMO_GUIAS);
        write(KEYS.RESENAS, DEMO_RESENAS);
        write(KEYS.RESERVAS, []);
    }

    /* ---- normalización de ciudades ---- */
    function normalizar(txt) {
        return String(txt || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').trim();
    }
    function destinoDeCiudad(ciudad) {
        const c = normalizar(ciudad);
        return DESTINOS.find(d => normalizar(d.ciudad) === c) || null;
    }

    /* ---- guías ---- */
    function getGuias() { init(); return read(KEYS.GUIAS, []); }
    function addGuia(guia) {
        const list = getGuias();
        const nuevo = { id: nextId(list), ...guia };
        list.unshift(nuevo);
        return write(KEYS.GUIAS, list) ? nuevo : null;
    }
    function getCiudades() {
        return [...new Set(getGuias().map(g => g.ciudad))].sort((a, b) => a.localeCompare(b, 'es'));
    }

    /* ---- reservas ---- */
    function getReservas() { init(); return read(KEYS.RESERVAS, []); }
    function addReserva(reserva) {
        const list = getReservas();
        const nueva = { id: nextId(list), creado_en: new Date().toISOString(), ...reserva };
        list.unshift(nueva);
        return write(KEYS.RESERVAS, list) ? nueva : null;
    }
    function updateEstadoReserva(id, estado) {
        const list = getReservas().map(r => Number(r.id) === Number(id) ? { ...r, estado } : r);
        write(KEYS.RESERVAS, list);
    }
    function deleteReserva(id) {
        write(KEYS.RESERVAS, getReservas().filter(r => Number(r.id) !== Number(id)));
    }

    /* ---- reseñas ---- */
    function getResenas() { init(); return read(KEYS.RESENAS, []); }
    function addResena(resena) {
        const list = getResenas();
        list.unshift({ id: nextId(list), ...resena });
        return write(KEYS.RESENAS, list);
    }

    return {
        DESTINOS, normalizar, destinoDeCiudad,
        getGuias, addGuia, getCiudades,
        getReservas, addReserva, updateEstadoReserva, deleteReserva,
        getResenas, addResena
    };
})();
