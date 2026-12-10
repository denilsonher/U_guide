/* ============ U guide · utilidades de interfaz compartidas ============ */
const UGuideUI = (() => {
    const COLORES = ['#0f4c5c', '#1b6b7e', '#e07a5f', '#7c5cbf', '#2f855a', '#c05621', '#2b6cb0'];

    // Evita inyección de HTML (XSS) al pintar texto escrito por usuarios
    function esc(valor) {
        return String(valor ?? '').replace(/[&<>"']/g, c => (
            { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
        ));
    }
    function iniciales(nombre) {
        const partes = String(nombre || '?').trim().split(/\s+/);
        return ((partes[0] || '?')[0] + (partes[1] ? partes[1][0] : '')).toUpperCase();
    }
    function colorPara(nombre) {
        let h = 0;
        for (const ch of String(nombre)) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
        return COLORES[h % COLORES.length];
    }
    function estrellas(n) {
        n = Math.max(0, Math.min(5, Math.round(Number(n) || 0)));
        return '★'.repeat(n) + '☆'.repeat(5 - n);
    }
    function bs(n) { return 'Bs. ' + Number(n || 0).toFixed(2); }
    function codigoReserva(id) { return 'UG-' + String(id).padStart(4, '0'); }
    function soloDigitos(tel) { return String(tel || '').replace(/\D/g, ''); }
    function whatsappLink(tel, mensaje) {
        return `https://wa.me/${soloDigitos(tel)}${mensaje ? '?text=' + encodeURIComponent(mensaje) : ''}`;
    }
    function hoyISO() {
        const d = new Date();
        d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
        return d.toISOString().slice(0, 10);
    }
    function formatoFecha(iso) {
        if (!iso) return '';
        const [y, m, d] = String(iso).slice(0, 10).split('-');
        return `${d}/${m}/${y}`;
    }

    // Notificaciones tipo "toast"
    function toast(texto, tipo = 'ok') {
        let wrap = document.querySelector('.toast-wrap');
        if (!wrap) {
            wrap = document.createElement('div');
            wrap.className = 'toast-wrap';
            wrap.setAttribute('role', 'status');
            document.body.appendChild(wrap);
        }
        const t = document.createElement('div');
        t.className = 'toast' + (tipo === 'error' ? ' error' : '');
        t.textContent = texto;
        wrap.appendChild(t);
        setTimeout(() => { t.style.opacity = '0'; t.style.transition = 'opacity .4s'; }, 3600);
        setTimeout(() => t.remove(), 4100);
    }

    function initNav() {
        const nav = document.querySelector('.navbar');
        const toggle = document.querySelector('.nav-toggle');
        const links = document.querySelector('.nav-actions');
        if (toggle && links) {
            toggle.addEventListener('click', () => {
                const abierto = links.classList.toggle('open');
                toggle.setAttribute('aria-expanded', abierto);
            });
            links.querySelectorAll('a').forEach(a => a.addEventListener('click', () => links.classList.remove('open')));
        }
        const onScroll = () => {
            if (nav) nav.classList.toggle('scrolled', window.scrollY > 40);
            const top = document.querySelector('.to-top');
            if (top) top.classList.toggle('show', window.scrollY > 600);
        };
        window.addEventListener('scroll', onScroll, { passive: true });
        onScroll();
    }

    function initToTop() {
        const b = document.createElement('button');
        b.className = 'to-top';
        b.setAttribute('aria-label', 'Volver arriba');
        b.textContent = '↑';
        b.addEventListener('click', () => window.scrollTo({ top: 0, behavior: 'smooth' }));
        document.body.appendChild(b);
    }

    // Aparición suave al hacer scroll
    let observer = null;
    function revealAll() {
        const els = document.querySelectorAll('.reveal:not(.in)');
        if (!('IntersectionObserver' in window)) { els.forEach(e => e.classList.add('in')); return; }
        if (!observer) {
            observer = new IntersectionObserver(entries => {
                entries.forEach(en => { if (en.isIntersecting) { en.target.classList.add('in'); observer.unobserve(en.target); } });
            }, { threshold: 0.12 });
        }
        els.forEach(e => observer.observe(e));
    }

    function init() { initToTop(); initNav(); revealAll(); }

    return { esc, iniciales, colorPara, estrellas, bs, codigoReserva, whatsappLink, hoyISO, formatoFecha, toast, revealAll, init };
})();
