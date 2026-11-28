const UGuideStore = (() => {
    const KEYS = {
        GUIAS: 'uguide_guias_v1',
        RESERVAS: 'uguide_reservas_v1',
        RESENAS: 'uguide_resenas_v1'
    };

    const DEMO_GUIAS = [
        {
            id: 1,
            nombre: 'Lucía Mamani',
            ciudad: 'Cochabamba',
            idiomas: 'Español, Quechua, Inglés',
            especialidad: 'Gastronomía y Mercados Tradicionales',
            tarifa_hora: 85.0,
            tarifa_tour: 240.0,
            whatsapp: '+591 70000001',
            bio: 'Apasionada por la cocina cochabambina, chicherías tradicionales y rutas por mercados locales.',
            foto: ''
        },
        {
            id: 2,
            nombre: 'Mateo Villarroel',
            ciudad: 'La Paz',
            idiomas: 'Español, Inglés, Francés',
            especialidad: 'Historia Urbana, Miradores y Teleférico',
            tarifa_hora: 110.0,
            tarifa_tour: 300.0,
            whatsapp: '+591 70000002',
            bio: 'Guía independiente enfocado en arquitectura paceña, historia andina y recorridos a pie.',
            foto: ''
        },
        {
            id: 3,
            nombre: 'Valeria Siles',
            ciudad: 'Sucre',
            idiomas: 'Español, Inglés',
            especialidad: 'Patrimonio Colonial y Rutas Culturales',
            tarifa_hora: 90.0,
            tarifa_tour: 250.0,
            whatsapp: '+591 70000003',
            bio: 'Recorridos tranquilos por casas históricas, plazas y cafés de especialidad en el centro histórico.',
            foto: ''
        }
    ];

    const DEMO_RESENAS = [
        {
            id: 1,
            guia_id: 1,
            autor: 'Carlos Andrade',
            calificacion: 5,
            comentario: 'Excelente recorrido gastronómico por La Cancha y Quillacollo, muy atenta y conocedora.'
        }
    ];

    function init() {
        if (!localStorage.getItem(KEYS.GUIAS)) {
            localStorage.setItem(KEYS.GUIAS, JSON.stringify(DEMO_GUIAS));
        }
        if (!localStorage.getItem(KEYS.RESENAS)) {
            localStorage.setItem(KEYS.RESENAS, JSON.stringify(DEMO_RESENAS));
        }
        if (!localStorage.getItem(KEYS.RESERVAS)) {
            localStorage.setItem(KEYS.RESERVAS, JSON.stringify([]));
        }
    }

    function getGuias() {
        init();
        return JSON.parse(localStorage.getItem(KEYS.GUIAS));
    }

    function addGuia(guia) {
        const list = getGuias();
        const nextId = list.length ? Math.max(...list.map(g => Number(g.id))) + 1 : 1;
        list.unshift({ id: nextId, ...guia });
        localStorage.setItem(KEYS.GUIAS, JSON.stringify(list));
    }

    function getReservas() {
        init();
        return JSON.parse(localStorage.getItem(KEYS.RESERVAS));
    }

    function addReserva(reserva) {
        const list = getReservas();
        const nextId = list.length ? Math.max(...list.map(r => Number(r.id))) + 1 : 1;
        list.unshift({ id: nextId, ...reserva });
        localStorage.setItem(KEYS.RESERVAS, JSON.stringify(list));
    }

    function updateEstadoReserva(id, estado) {
        const list = getReservas().map(r => Number(r.id) === Number(id) ? { ...r, estado } : r);
        localStorage.setItem(KEYS.RESERVAS, JSON.stringify(list));
    }

    function getResenas() {
        init();
        return JSON.parse(localStorage.getItem(KEYS.RESENAS));
    }

    function addResena(resena) {
        const list = getResenas();
        const nextId = list.length ? Math.max(...list.map(r => Number(r.id))) + 1 : 1;
        list.unshift({ id: nextId, ...resena });
        localStorage.setItem(KEYS.RESENAS, JSON.stringify(list));
    }

    return {
        getGuias,
        addGuia,
        getReservas,
        addReserva,
        updateEstadoReserva,
        getResenas,
        addResena
    };
})();
