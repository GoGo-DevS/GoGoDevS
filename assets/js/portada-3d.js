/* ===========================================================================
   Portada 3D de gogodevs.cl: la historia que avanza con el scroll (30-11-2026)
   ===========================================================================

   QUE HACE
   La portada cuenta en tres fases como una web rota vuelve a traer clientes, y la
   escena avanza segun cuanto se ha bajado. Hay dos formas de dibujarla:

   1. EN VIVO (la normal). La escena 3D se dibuja de verdad, con la tarjeta de
      video, dentro de un worker (assets/js/portada-3d-vivo.js, que sale de
      docs/portada-3d/). La pagina solo le manda el avance. Pesa 142 KB
      comprimido y no baja ningun cuadro.
   2. CON CUADROS (respaldo). 121 imagenes webp por forma, dibujadas en un
      <canvas>. Se usa cuando no hay tarjeta de video utilizable (un Chrome con
      la aceleracion apagada dibuja WebGL por software y seria peor), cuando el
      navegador no deja dibujar desde un worker, o si la escena en vivo falla.

   POR QUE EN VIVO (30-11-2026)
   La primera version usaba solo cuadros. Grabado en un Redmi 13C: la pagina
   normal se movia a 50 cuadros por segundo y la historia a 2-8, porque cada
   paso obligaba a decodificar una imagen de 720x1280. Ese telefono tiene
   tarjeta de video de sobra para dibujar la escena misma.

   POR QUE CUADROS Y NO UN <video> EN EL RESPALDO
   Mover video.currentTime con el scroll se traba: el decodificador solo salta
   bien a cuadros clave. Con imagenes, cada posicion es un drawImage.

   LO QUE NO SE NEGOCIA
   - La pagina se ve completa antes de que esto cargue: el primer cuadro es un
     <img> del HTML (el LCP) y este archivo llega con defer.
   - Nada de esto compite con la carga. Despues del evento load, y con el
     navegador libre, se parte el worker de la escena (o se bajan los cuadros,
     de grueso a fino) y se BAJA GSAP sin ejecutar. GSAP se ejecuta con el
     primer gesto de la persona (tocar, rueda, tecla, scroll): ejecutarlo al
     quedar libre dejaba una tarea de 54 a 64 ms pegada al final de la carga.
     En el respaldo se bajan 16 cuadros al cargar y el resto con el primer
     gesto: un robot de buscador (sin tarjeta de video ni gestos) pedia los 121.
   - El pintado se cuida tanto como la carga. Medido en un Chrome sin
     aceleracion de video (pinta por software): cada capa a pantalla completa
     cuesta. Por eso el lienzo es opaco, el poster se esconde cuando ya hay
     cuadros y no hay velos de pantalla completa sobre la escena.
   - El alto de la seccion lo reserva el CSS (html.historia-viva): nada salta.
   - Con "menos movimiento" no hay scroll animado. Se ofrece un boton para
     verlo, y recien ahi se activa (decision de quien mira, no nuestra).
   - El sonido no existe hasta que alguien aprieta "Activar sonido": ni se
     descarga.
   =========================================================================== */
(function () {
  'use strict';

  var raiz = document.querySelector('[data-historia]');
  if (!raiz) return;
  var html = document.documentElement;
  var VERSION = '20261130-3d';
  var menos = window.matchMedia('(prefers-reduced-motion: reduce)');

  /* Version quieta: lo unico que se ofrece es verla animada, si la persona quiere. */
  if (!html.classList.contains('historia-viva')) {
    var activar = raiz.querySelector('[data-historia-activar]');
    var conexion = navigator.connection || {};
    if (activar && menos.matches && !conexion.saveData) {
      activar.hidden = false;
      activar.addEventListener('click', function () {
        try { sessionStorage.setItem('gg_historia', 'si'); } catch (e) { return; }
        window.scrollTo(0, 0);
        window.location.reload();
      });
    }
    return;
  }

  /* Navegador sin fetch ni Promise (muy viejo): se queda con la version quieta. */
  if (!window.fetch || !window.Promise) { html.classList.remove('historia-viva'); return; }

  var escenario = raiz.querySelector('.historia__escenario');
  var lienzo = raiz.querySelector('.historia__lienzo');
  var ctx = null;                      // el lienzo no se toca hasta despues del load
  var N = parseInt(raiz.getAttribute('data-cuadros'), 10) || 121;
  var apaisado = window.matchMedia('(min-aspect-ratio: 1/1)');
  var capas = {};
  Array.prototype.forEach.call(raiz.querySelectorAll('[data-capa]'), function (c) {
    capas[c.getAttribute('data-capa')] = c;
  });

  /* Los mismos tiempos que TIEMPOS en docs/portada-3d/escena.js. */
  var FASES = {
    portadaSale: 0.035,
    fase1: [0.085, 0.325],
    fase2: [0.375, 0.635],
    fase3: [0.685, 0.895],
    casos: 0.935
  };

  /* ---------------- cuadros ---------------- */
  var forma, imagenes, estado, generacion = 0;
  var objetivo = 0, exacto = 0, dibujado = '', restoPedido = false;
  var cola = [], enVuelo = 0, MAXIMO = 6;
  /* Tiempo real entre un pintado y el siguiente mientras se baja. Con el equipo holgado
     (menos de 22 ms) se mezclan dos cuadros vecinos y el movimiento se ve continuo; si va
     justo (un Chrome sin aceleracion de video pinta cada 45-55 ms) se dibuja uno por vez:
     mezclar seria el doble de trabajo justo donde no sobra. */
  var msMedio = 16, ultimoPintado = 0, reposo = 0;

  function preparar() {
    generacion++;
    forma = apaisado.matches ? 'e' : 'm';
    /* Opaco: el navegador no tiene que mezclar el lienzo con lo que hay debajo. */
    if (!ctx) ctx = lienzo.getContext('2d', { alpha: false });
    lienzo.width = forma === 'e' ? 1440 : 720;
    lienzo.height = forma === 'e' ? 810 : 1280;
    imagenes = new Array(N);
    estado = new Uint8Array(N);          // 0 sin pedir, 1 en camino, 2 lista, 3 fallo
    cola = []; dibujado = '';
    lienzo.classList.remove('hay-cuadros');
    escenario.classList.remove('con-cuadros');
  }
  function ruta(i) {
    return '/assets/img/portada-3d/' + forma + '/' + ('00' + i).slice(-3) + '.webp?v=' + VERSION;
  }
  function pedir(i) {
    if (i < 0 || i >= N || estado[i]) return;
    estado[i] = 1; cola.push(i);
  }
  function bombear() {
    while (enVuelo < MAXIMO && cola.length) {
      /* primero lo mas cercano a donde esta mirando la persona */
      var mejor = 0, distancia = Infinity;
      for (var k = 0; k < cola.length; k++) {
        var d = Math.abs(cola[k] - objetivo);
        if (d < distancia) { distancia = d; mejor = k; }
      }
      cargar(cola.splice(mejor, 1)[0], generacion);
    }
  }
  function cargar(i, gen) {
    enVuelo++;
    var img = new Image();
    img.decoding = 'async';
    var terminado = false;
    function fin(ok) {
      if (terminado) return; terminado = true;
      enVuelo--;
      if (gen === generacion) {
        if (ok) { imagenes[i] = img; estado[i] = 2; dibujar(); }
        else { estado[i] = 3; }
      }
      bombear();
    }
    img.onload = function () {
      if (img.decode) img.decode().then(function () { fin(true); }, function () { fin(true); });
      else fin(true);
    };
    img.onerror = function () { fin(false); };
    img.src = ruta(i);
  }
  function tanda(paso, desde, hasta) {
    for (var i = desde; i <= hasta; i += paso) pedir(i);
    bombear();
  }
  /* De grueso a fino: primero un cuadro de cada 8 en toda la historia, despues el resto. */
  function pedirResto() {
    if (restoPedido) return; restoPedido = true;
    tanda(8, 0, N - 1); tanda(4, 0, N - 1); tanda(2, 0, N - 1); tanda(1, 0, N - 1);
  }
  /* El cuadro listo mas cercano al que toca: asi nunca queda en blanco mientras carga. */
  function masCercano(i) {
    if (estado[i] === 2) return i;
    for (var d = 1; d < N; d++) {
      if (i - d >= 0 && estado[i - d] === 2) return i - d;
      if (i + d < N && estado[i + d] === 2) return i + d;
    }
    return -1;
  }
  /* Los cuadros se dibujan desde su <img> ya decodificado (img.decode() al cargar). Se probo
     tener los vecinos como ImageBitmap y fue PEOR: createImageBitmap desde un <img> trabaja en
     el hilo principal (con CPU x4: 17-22 tareas largas por recorrido contra 1-5 sin el). */
  function dibujar() {
    if (!ctx || !estado) return;
    var w = lienzo.width, h = lienzo.height;
    var base = Math.floor(exacto), parte = Math.round((exacto - base) * 16) / 16;
    var mezclar = msMedio < 22 && parte > 0 && parte < 1 && base + 1 < N && estado[base] === 2 && estado[base + 1] === 2;
    var k = -1, clave;
    if (mezclar) clave = base + ':' + parte;
    else { k = masCercano(objetivo); if (k < 0) return; clave = String(k); }
    if (clave === dibujado) return;
    if (mezclar) {
      ctx.drawImage(imagenes[base], 0, 0, w, h);
      ctx.globalAlpha = parte;
      ctx.drawImage(imagenes[base + 1], 0, 0, w, h);
      ctx.globalAlpha = 1;
    } else {
      ctx.drawImage(imagenes[k], 0, 0, w, h);
    }
    if (!dibujado) { lienzo.classList.add('hay-cuadros'); escenario.classList.add('con-cuadros'); }
    dibujado = clave;
  }
  /* Al quedarse quieta la persona no puede quedar una mezcla de dos cuadros en pantalla:
     se termina de llegar al cuadro entero mas cercano, en unos pocos pasos. */
  function asentar() {
    var falta = objetivo - exacto;
    if (Math.abs(falta) < 0.04) { exacto = objetivo; dibujar(); return; }
    exacto += falta * 0.4;
    dibujar();
    reposo = window.requestAnimationFrame(asentar);
  }

  /* ---------------- medicion en el equipo real ----------------
     Con ?diag en la direccion (o cuando sirve la pagina el servidor local de revision, puerto 8765)
     se muestra un recuadro con lo que esta pasando en ESTE equipo y se manda a /__diag. Existe porque
     dos veces se arreglo "a ojo" algo que en el telefono real seguia mal: lo que no se mide en el
     equipo de quien reclama, no se sabe. En el sitio publicado no corre (no hay puerto ni ?diag). */
  var DIAG = /[?&]diag\b/.test(window.location.search) || window.location.port === '8765';
  var diag = { motivo: '', tarjeta: '', obrero: null, avances: 0, cuadrosPagina: 0, huecoPeor: 0, ultimoAvance: 0, largas: 0 };
  function iniciarDiag() {
    var caja = document.createElement('pre');
    caja.setAttribute('aria-hidden', 'true');
    caja.style.cssText = 'position:fixed;left:4px;bottom:52px;z-index:99;margin:0;padding:4px 6px;max-width:92vw;white-space:pre-wrap;font:10px/1.25 monospace;color:#9effa0;background:rgba(0,0,0,.72);border-radius:4px;pointer-events:none';
    document.body.appendChild(caja);
    var ant = performance.now();
    (function cuenta(t) { diag.cuadrosPagina++; ant = t; window.requestAnimationFrame(cuenta); })(ant);
    try { new PerformanceObserver(function (l) { diag.largas += l.getEntries().length; }).observe({ type: 'longtask' }); } catch (e) { /* sin soporte */ }
    var id = Math.random().toString(36).slice(2, 8), n = 0;
    window.setInterval(function () {
      var o = diag.obrero || {};
      var datos = {
        id: id, n: n++, modo: modo || 'sin decidir', motivo: diag.motivo, listo: vivoListo, gsap: !!window.gsap,
        tarjeta: o.tarjeta || diag.tarjeta, p: +avance.p.toFixed(3),
        pagina_cps: diag.cuadrosPagina, avances_ps: diag.avances, hueco_peor_ms: Math.round(diag.huecoPeor), largas: diag.largas,
        obrero_cps: o.cuadros || 0, obrero_ms: +(o.msMedio || 0).toFixed(1), obrero_peor_ms: +(o.msPeor || 0).toFixed(1),
        con_tarjeta_ms: +(o.msConTarjeta || 0).toFixed(1), armado: o.armado || null, lienzo: o.tam || [lienzo.width, lienzo.height],
        raf_obrero: o.raf, perdido: o.perdido || 0, ms_medio_cuadros: +msMedio.toFixed(1),
        dpr: window.devicePixelRatio, vista: [window.innerWidth, window.innerHeight], ua: navigator.userAgent
      };
      diag.cuadrosPagina = 0; diag.avances = 0; diag.huecoPeor = 0; diag.largas = 0; diag.obrero = null;
      caja.textContent = 'modo ' + datos.modo + (datos.motivo ? ' (' + datos.motivo + ')' : '') + '\n' + (datos.tarjeta || 'tarjeta ?').slice(0, 60) +
        '\npagina ' + datos.pagina_cps + ' c/s  avances ' + datos.avances_ps + '/s  hueco ' + datos.hueco_peor_ms + ' ms' +
        '\nescena ' + datos.obrero_cps + ' c/s  ' + datos.obrero_ms + ' ms (peor ' + datos.obrero_peor_ms + ', con tarjeta ' + datos.con_tarjeta_ms + ')' +
        '\nlienzo ' + datos.lienzo.join('x') + '  dpr ' + datos.dpr + '  p ' + datos.p;
      try {
        var cuerpo = JSON.stringify(datos);
        if (navigator.sendBeacon) navigator.sendBeacon('/__diag', cuerpo);
        else fetch('/__diag', { method: 'POST', body: cuerpo, keepalive: true }).catch(function () {});
      } catch (e) { /* sin red: queda el recuadro */ }
    }, 1000);
  }

  /* ---------------- en vivo ----------------
     La escena se dibuja en un worker sobre un lienzo propio. Aca solo se decide si se
     puede, se le pasa el tamano y el avance, y se vuelve a los cuadros si algo falla. */
  var modo = '', obrero = null, lienzoVivo = null, vivoListo = false, vigia = 0, tamano = null;

  function puedeVivo() {
    /* diag.motivo guarda POR QUE no se pudo: es lo primero que hay que saber cuando en un equipo va mal. */
    if (/[?&]cuadros\b/.test(window.location.search)) { diag.motivo = 'forzado con ?cuadros'; return false; }   // para comparar los dos caminos a mano
    if (!window.Worker) { diag.motivo = 'sin Worker'; return false; }
    if (!window.OffscreenCanvas || !HTMLCanvasElement.prototype.transferControlToOffscreen) { diag.motivo = 'sin OffscreenCanvas'; return false; }
    try {
      /* failIfMajorPerformanceCaveat: si WebGL iria por software, no hay contexto. */
      var prueba = document.createElement('canvas');
      /* ?vivo fuerza la escena en vivo aunque WebGL vaya por software: solo para medir si conviene. */
      var forzar = /[?&]vivo/.test(window.location.search);
      var gl = prueba.getContext('webgl2', { failIfMajorPerformanceCaveat: !forzar }) || prueba.getContext('webgl', { failIfMajorPerformanceCaveat: !forzar });
      if (!gl) { diag.motivo = 'sin WebGL con tarjeta (aceleracion apagada o tarjeta en lista negra)'; return false; }
      var info = gl.getExtension('WEBGL_debug_renderer_info');
      var tarjeta = info ? String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)) : '';
      diag.tarjeta = tarjeta;
      var soltar = gl.getExtension('WEBGL_lose_context');
      if (soltar) soltar.loseContext();
      if (!forzar && /swiftshader|basic render|llvmpipe|software|warp/i.test(tarjeta)) { diag.motivo = 'WebGL por software'; return false; }
      return true;
    } catch (e) { diag.motivo = 'error al probar WebGL: ' + e; return false; }
  }
  function tamanoVivo() {
    var dpr = Math.min(window.devicePixelRatio || 1, 2);
    var w = Math.max(2, Math.round(lienzoVivo.clientWidth * dpr)), h = Math.max(2, Math.round(lienzoVivo.clientHeight * dpr));
    var tope = 2400000;                                   // pixeles: mas que eso no se nota y si se paga
    if (w * h > tope) { var f = Math.sqrt(tope / (w * h)); w = Math.round(w * f); h = Math.round(h * f); }
    return { ancho: w, alto: h };
  }
  function iniciarVivo() {
    try {
      lienzoVivo = document.createElement('canvas');
      lienzoVivo.className = 'historia__lienzo historia__lienzo--vivo';
      lienzoVivo.setAttribute('aria-hidden', 'true');
      lienzo.parentNode.insertBefore(lienzoVivo, lienzo);
      tamano = tamanoVivo();
      lienzoVivo.width = tamano.ancho; lienzoVivo.height = tamano.alto;
      var fuera = lienzoVivo.transferControlToOffscreen();
      obrero = new Worker('/assets/js/portada-3d-vivo.js?v=' + VERSION);
      obrero.onmessage = function (e) {
        if (e.data.tipo === 'listo') {
          vivoListo = true;
          window.clearTimeout(vigia);
          obrero.postMessage({ tipo: 'p', p: avance.p });
          lienzoVivo.classList.add('hay-cuadros');
          /* el poster se esconde cuando el lienzo ya termino de aparecer encima */
          window.setTimeout(function () { if (modo === 'vivo') escenario.classList.add('con-cuadros'); }, 450);
        } else if (e.data.tipo === 'diag') { diag.obrero = e.data; }
        else if (e.data.tipo === 'error') { diag.motivo = 'el worker fallo: ' + e.data.detalle; aCuadros(); }
      };
      obrero.onerror = function (e) { diag.motivo = 'el worker no cargo: ' + ((e && e.message) || ''); aCuadros(); };
      obrero.postMessage({
        tipo: 'iniciar', lienzo: fuera, ancho: tamano.ancho, alto: tamano.alto, diag: DIAG,
        logo: '/assets/img/portada-3d/logo-3d.webp?v=' + VERSION, fuente: '/assets/fonts/montserrat-latin.woff2'
      }, [fuera]);
      vigia = window.setTimeout(function () { if (!vivoListo) { diag.motivo = 'el worker no estuvo listo en 12 s'; aCuadros(); } }, 12000);
      if (window.ResizeObserver) {
        var espera = 0;
        new ResizeObserver(function () {
          window.clearTimeout(espera);
          espera = window.setTimeout(function () {
            if (modo !== 'vivo' || !obrero) return;
            var nuevo = tamanoVivo();
            if (nuevo.ancho === tamano.ancho && nuevo.alto === tamano.alto) return;
            tamano = nuevo;
            obrero.postMessage({ tipo: 'tamano', ancho: nuevo.ancho, alto: nuevo.alto });
          }, 160);
        }).observe(lienzoVivo);
      }
    } catch (e) { diag.motivo = 'error al partir en vivo: ' + e; aCuadros(); }
  }
  /* Si la escena en vivo no parte o se cae, se sigue con los cuadros: la historia no se pierde. */
  function aCuadros() {
    if (modo === 'cuadros') return;
    modo = 'cuadros'; vivoListo = false;
    window.clearTimeout(vigia);
    if (obrero) { obrero.terminate(); obrero = null; }
    if (lienzoVivo && lienzoVivo.parentNode) lienzoVivo.parentNode.removeChild(lienzoVivo);
    lienzoVivo = null;
    escenario.classList.remove('con-cuadros');
    partirCuadros();
  }
  function partirCuadros() {
    if (!estado) preparar();
    /* Sin gesto se bajan solo los primeros 16 cuadros (unos 320 KB). El resto llega con el primer
       gesto, de grueso a fino. Asi quien no baja no descarga 2,4 MB, y eso incluye a los robots de
       los buscadores: dibujan sin tarjeta de video, caen a este respaldo y no hacen gestos. El costo
       es que en una red lenta el primer recorrido parte con cuadros de menos; se acepta porque este
       camino ya es solo el respaldo (lo normal es la escena en vivo, que no baja cuadros). */
    tanda(2, 0, 30);
    if (activado) pedirResto();
    if (activado) { exacto = avance.p * (N - 1); objetivo = Math.round(exacto); dibujar(); }
  }

  /* ---------------- avance ---------------- */
  var avance = { p: 0 };
  function alAvanzar() {
    var p = avance.p;
    if (DIAG) {
      var ya = performance.now();
      if (diag.ultimoAvance && ya - diag.ultimoAvance < 400 && ya - diag.ultimoAvance > diag.huecoPeor) diag.huecoPeor = ya - diag.ultimoAvance;
      diag.ultimoAvance = ya; diag.avances++;
    }
    if (modo === 'vivo') {
      if (vivoListo) obrero.postMessage({ tipo: 'p', p: p });
    } else {
      var ahora = performance.now(), dt = ahora - ultimoPintado;
      ultimoPintado = ahora;
      if (dt > 4 && dt < 120) msMedio += (dt - msMedio) * 0.12;  // solo cuenta el movimiento seguido
      exacto = p * (N - 1);
      objetivo = Math.round(exacto);
      window.cancelAnimationFrame(reposo);
      window.clearTimeout(alAvanzar.espera);
      alAvanzar.espera = window.setTimeout(asentar, 140);
      dibujar();
    }
    capas.portada.classList.toggle('esta-fuera', p > 0.06);
    capas.casos.classList.toggle('esta-activa', p > 0.9);
    if (sonido.activo) sonido.avance(p);
  }

  function altoCabecera() {
    var cab = document.querySelector('.site-header');
    return cab ? cab.offsetHeight : 68;
  }

  function armarScroll() {
    var gsap = window.gsap, ScrollTrigger = window.ScrollTrigger;
    if (!gsap || !ScrollTrigger) return;
    gsap.registerPlugin(ScrollTrigger);
    ScrollTrigger.config({ ignoreMobileResize: true });

    var tl = gsap.timeline({
      defaults: { ease: 'none' },
      scrollTrigger: {
        trigger: raiz,
        start: function () { return 'top ' + altoCabecera() + 'px'; },
        end: function () { return '+=' + Math.max(1, raiz.offsetHeight - escenario.offsetHeight); },
        scrub: 0.25,
        invalidateOnRefresh: true
      }
    });
    tl.to(avance, { p: 1, duration: 1, onUpdate: alAvanzar }, 0);

    /* portada: se va hacia arriba cuando la camara empieza a acercarse */
    var cajaPortada = capas.portada.querySelector('.historia__caja');
    tl.to(capas.portada, { opacity: 0, duration: 0.04 }, FASES.portadaSale);
    tl.to(cajaPortada, { y: -46, duration: 0.04, ease: 'power1.in' }, FASES.portadaSale);

    /* cada fase: el texto entra frenando y sale antes de que cambie la escena.
       OJO: se anima SOLO la caja del texto, que tiene capa propia (will-change en el CSS), y solo
       opacidad y desplazamiento. Animar la opacidad de la capa entera, sin capa propia, hacia que el
       navegador repintara el escenario completo en cada paso: en un telefono la pagina caia de 60 a
       10-33 cuadros por segundo justo en estos tramos, y la escena se quedaba sin avances. */
    ['fase-1', 'fase-2', 'fase-3'].forEach(function (nombre, n) {
      var caja = capas[nombre].querySelector('.historia__caja');
      var tiempos = [FASES.fase1, FASES.fase2, FASES.fase3][n];
      tl.fromTo(caja, { opacity: 0, y: 30 }, { opacity: 1, y: 0, duration: 0.04, ease: 'power2.out' }, tiempos[0]);
      tl.to(caja, { opacity: 0, y: -22, duration: 0.03, ease: 'power1.in' }, tiempos[1]);
    });

    /* casos: aparece la caja (con su velo) y las tarjetas suben una tras otra */
    var cajaCasos = capas.casos.querySelector('.historia__caja');
    var tarjetas = capas.casos.querySelectorAll('.caso3d');
    tl.fromTo(cajaCasos, { opacity: 0 }, { opacity: 1, duration: 0.025 }, FASES.casos);
    tl.fromTo(tarjetas, { y: 34 }, { y: 0, duration: 0.03, ease: 'power2.out', stagger: 0.008 }, FASES.casos + 0.004);

    /* Si alguien llega a una tarjeta con el teclado, se le lleva al final de la historia. */
    capas.casos.addEventListener('focusin', function () {
      var st = tl.scrollTrigger;
      if (st && st.progress < 0.97) window.scrollTo({ top: st.end, behavior: 'auto' });
    });

    alAvanzar();
  }

  /* Celular que se gira o ventana que cambia de proporcion: se cambia de juego de cuadros.
     Va fuera de armarScroll porque puede pasar antes de que GSAP se haya ejecutado. */
  function alCambiarForma() {
    if (modo !== 'cuadros' || !estado) return;   // en vivo el worker se entera por el tamano; sin cuadros pedidos no hay nada que cambiar
    if ((apaisado.matches ? 'e' : 'm') === forma) return;
    preparar();
    restoPedido = false;
    tanda(2, 0, 30);
    if (activado) pedirResto();
    if (window.ScrollTrigger) window.ScrollTrigger.refresh();
  }
  if (apaisado.addEventListener) apaisado.addEventListener('change', alCambiarForma);
  else if (apaisado.addListener) apaisado.addListener(alCambiarForma);

  /* GSAP se baja como texto y se ejecuta despues, cada parte en su propia tarea:
     asi ninguna pasa de unos pocos milisegundos y el primer gesto no se traba. */
  var GUIONES = ['/assets/js/vendor/gsap.min.js?v=3.13.0', '/assets/js/vendor/ScrollTrigger.min.js?v=3.13.0'];
  var bajada = null, activado = false;
  function bajarGsap() {
    if (!bajada) {
      bajada = Promise.all(GUIONES.map(function (url) {
        return fetch(url).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.text(); });
      }));
    }
    return bajada;
  }
  function ejecutar(codigo) {
    var s = document.createElement('script');
    s.text = codigo;
    document.head.appendChild(s);
  }
  function activar() {
    if (activado) return; activado = true;
    /* Con cuadros: el primer gesto pide lo que falte (en 3G se esperaba hasta aca). Si el gesto
       llega antes de partir(), todavia no hay modo: partirCuadros() ve que ya hubo gesto. */
    if (modo === 'cuadros') { if (!estado) preparar(); pedirResto(); }
    bajarGsap().then(function (codigos) {
      ejecutar(codigos[0]);
      window.setTimeout(function () {
        ejecutar(codigos[1]);
        window.setTimeout(armarScroll, 0);
      }, 0);
    }).catch(sinGsap);
  }
  /* Si GSAP no llega, la seccion vuelve a su forma quieta, pero solo si la persona
     sigue arriba: achicar la pagina con alguien leyendo mas abajo lo dejaria perdido. */
  function sinGsap() {
    if (window.scrollY < window.innerHeight * 0.5) html.classList.remove('historia-viva');
  }

  /* ---------------- sonido (no existe hasta que se pide) ----------------
     Seis efectos reales, CC0 (docs/portada-3d/sonidos.py dice de donde sale cada uno),
     40 KB en total. Suenan al cruzar su punto de la historia BAJANDO; subiendo no. */
  var sonido = {
    activo: false, cargado: false, ctx: null, salida: null, pistas: {}, ultimo: 0,
    /* [avance, archivo, volumen, tono] */
    marcas: [
      [0.172, 'error', 0.5, 1], [0.240, 'error', 0.5, 0.94],
      [0.300, 'quiebre', 0.4, 1],
      [0.450, 'escaner', 0.55, 1],
      [0.625, 'listo', 0.5, 1],
      [0.692, 'toque', 0.6, 1],
      [0.730, 'mensaje', 0.5, 1.00], [0.752, 'mensaje', 0.45, 1.08], [0.773, 'mensaje', 0.5, 0.95],
      [0.794, 'mensaje', 0.45, 1.12], [0.815, 'mensaje', 0.5, 1.02], [0.836, 'mensaje', 0.45, 0.92],
      [0.857, 'mensaje', 0.5, 1.06], [0.878, 'mensaje', 0.45, 0.98], [0.899, 'mensaje', 0.5, 1.10]
    ],
    encender: function (boton) {
      var yo = this;
      var Contexto = window.AudioContext || window.webkitAudioContext;
      if (!Contexto) { boton.hidden = true; return; }
      if (!yo.ctx) {
        yo.ctx = new Contexto();
        yo.salida = yo.ctx.createGain();
        yo.salida.gain.value = 0.9;
        yo.salida.connect(yo.ctx.destination);
      }
      if (yo.ctx.state === 'suspended') yo.ctx.resume();
      yo.activo = true; yo.ultimo = avance.p;
      if (yo.cargado) { yo.tocar('toque', 0.6, 1); return; }
      yo.cargado = true;
      ['toque', 'error', 'quiebre', 'escaner', 'listo', 'mensaje'].forEach(function (nombre) {
        fetch('/assets/audio/portada-3d/' + nombre + '.mp3?v=' + VERSION)
          .then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.arrayBuffer(); })
          .then(function (datos) { return new Promise(function (ok, mal) { yo.ctx.decodeAudioData(datos, ok, mal); }); })
          .then(function (pista) {
            yo.pistas[nombre] = pista;
            /* un toque al encender: confirma que el sonido quedo andando */
            if (nombre === 'toque' && yo.activo) yo.tocar('toque', 0.6, 1);
          })
          .catch(function () { /* sin ese sonido: la historia sigue igual */ });
      });
    },
    apagar: function () { this.activo = false; },
    tocar: function (nombre, volumen, tono) {
      var pista = this.pistas[nombre];
      if (!pista || !this.ctx) return;
      var fuente = this.ctx.createBufferSource();
      var nivel = this.ctx.createGain();
      fuente.buffer = pista; fuente.playbackRate.value = tono || 1;
      nivel.gain.value = volumen;
      fuente.connect(nivel); nivel.connect(this.salida);
      fuente.start();
    },
    avance: function (p) {
      /* solo suenan los puntos que se cruzan bajando, y nunca un salto largo entero */
      if (p > this.ultimo && p - this.ultimo < 0.2) {
        for (var i = 0; i < this.marcas.length; i++) {
          var m = this.marcas[i];
          if (m[0] > this.ultimo && m[0] <= p) this.tocar(m[1], m[2], m[3]);
        }
      }
      this.ultimo = p;
    }
  };
  var botonSonido = raiz.querySelector('[data-historia-sonido]');
  if (botonSonido) {
    botonSonido.addEventListener('click', function () {
      var prender = botonSonido.getAttribute('aria-pressed') !== 'true';
      botonSonido.setAttribute('aria-pressed', prender ? 'true' : 'false');
      botonSonido.textContent = prender ? 'Quitar sonido' : 'Activar sonido';
      if (prender) sonido.encender(botonSonido); else sonido.apagar();
    });
    document.addEventListener('visibilitychange', function () {
      if (!sonido.ctx || !sonido.activo) return;
      if (document.hidden) sonido.ctx.suspend(); else sonido.ctx.resume();
    });
  }

  /* El chat se abre solo en escritorio: mientras la historia ocupa la pantalla se le pide
     esperar (chat-widget.js mira esta clase y escucha el evento). */
  html.classList.add('historia-en-pantalla');
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (entradas) {
      var dentro = entradas[0].isIntersecting;
      html.classList.toggle('historia-en-pantalla', dentro);
      if (!dentro) document.dispatchEvent(new CustomEvent('gg:historia-fuera'));
    }, { threshold: 0.25 }).observe(escenario);
  }

  /* ---------------- arranque: despues del load, cuando el navegador queda libre ---------------- */
  var gesto = false;
  function partir() {
    if (DIAG) iniciarDiag();
    /* Las tarjetas del final se arman ahora, con la pagina ya cargada y el navegador libre: sus
       imagenes se bajan y decodifican aca y no en el momento en que aparecen. */
    capas.casos.classList.add('esta-lista');
    Array.prototype.forEach.call(capas.casos.querySelectorAll('img'), function (img) {
      if (img.decode) img.decode().catch(function () {});
    });
    modo = puedeVivo() ? 'vivo' : 'cuadros';
    if (modo === 'vivo') iniciarVivo(); else partirCuadros();
    bajarGsap().catch(function () {});
    /* Pagina recargada o abierta a media historia: no hay gesto que esperar. */
    if (window.scrollY > 2 || gesto) activar();
  }
  function alQuedarLibre() {
    if (window.requestIdleCallback) window.requestIdleCallback(partir, { timeout: 1500 });
    else window.setTimeout(partir, 200);
  }
  if (document.readyState === 'complete') alQuedarLibre();
  else window.addEventListener('load', alQuedarLibre, { once: true });

  /* El primer gesto dice que la persona va a bajar: ahi se ejecuta GSAP y se pide el
     resto de los cuadros. El de scroll se saca solo al primer aviso: no anima nada. */
  ['pointerdown', 'touchstart', 'wheel', 'keydown', 'scroll'].forEach(function (tipo) {
    window.addEventListener(tipo, function alPrimerGesto() {
      window.removeEventListener(tipo, alPrimerGesto);
      gesto = true;
      if (document.readyState === 'complete') activar();
    }, { passive: true });
  });
})();
