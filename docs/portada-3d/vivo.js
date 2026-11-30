/* Entrada del worker que dibuja la escena EN VIVO en la portada (assets/js/portada-3d-vivo.js sale de
   empaquetar este archivo: `npm run empaquetar` en esta carpeta).

   Por que un worker: armar la escena (three.js, texturas, sombreadores) y pintar cada cuadro no pasa por
   el hilo de la pagina, asi que no frena el scroll ni le suma trabajo a la carga. La pagina solo manda
   el avance p y el tamano.

   Mensajes que recibe:  { tipo: 'iniciar', lienzo, ancho, alto, logo, fuente }  { tipo: 'p', p }
                         { tipo: 'tamano', ancho, alto }
   Mensajes que manda:   { tipo: 'listo' }  { tipo: 'error', detalle }
*/
import { crearEscena } from './nucleo.js';
import silueta from './fuentes/logo-silueta.json';

let lienzo = null, logo = null, escena = null, ancho = 0, alto = 0, avance = 0, creando = false, pendiente = 0, otraVez = false;
/* Medicion (solo si la pagina la pide): cuanto tarda cada cuadro de verdad en este equipo. */
let medir = false;
const med = { cuadros: 0, suma: 0, peor: 0, gpu: 0, nGpu: 0, armado: {}, perdido: 0 };
const alCuadro = self.requestAnimationFrame ? (f) => self.requestAnimationFrame(f) : (f) => setTimeout(f, 0);
const formaDe = (w, h) => (w / h >= 1 ? 'escritorio' : 'movil');

function avisarError(e) { self.postMessage({ tipo: 'error', detalle: String((e && e.message) || e) }); }

async function crear() {
  if (creando) { otraVez = true; return; }
  creando = true;
  try {
    do {
      otraVez = false;
      if (escena) { escena.liberar(); escena = null; }
      escena = await crearEscena({
        lienzo, ancho, alto, forma: formaDe(ancho, alto), vivo: true,
        k: ancho * alto < 1100000 ? 2 : 3,
        logo, logoVolteado: true, silueta,
        nuevoLienzo: (w, h) => new OffscreenCanvas(w, h),
      });
    } while (otraVez);
    /* Precalentar: se pinta una vez cada fase antes de avisar "listo". Asi los sombreadores se
       compilan y las texturas se suben ahora, y no a mitad del scroll (cada compilacion que cae
       en medio del recorrido es un tiron de 100 a 300 ms en un celular). El lienzo aun no se ve. */
    const t0 = performance.now();
    for (const p of [0.2, 0.34, 0.5, 0.6, 0.76, 0.9, 1]) escena.pintar(p);
    escena.renderer.getContext().finish();
    med.armado.calentar = Math.round(performance.now() - t0);
    escena.pintar(avance);
  } finally { creando = false; }
}

function pintar() {
  if (!medir) { escena.pintar(avance); return; }
  const t0 = performance.now();
  escena.pintar(avance);
  const dt = performance.now() - t0;
  med.cuadros++; med.suma += dt; if (dt > med.peor) med.peor = dt;
  /* Uno de cada 15 cuadros se espera a la tarjeta: asi se sabe cuanto tarda ella, no solo el JS. */
  if (med.cuadros % 15 === 0) {
    escena.renderer.getContext().finish();
    med.gpu += performance.now() - t0; med.nGpu++;
  }
}

function pintarPronto() {
  if (pendiente) return;
  pendiente = alCuadro(() => { pendiente = 0; if (escena && !creando) pintar(); });
}

self.onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.tipo === 'iniciar') {
      lienzo = m.lienzo; ancho = m.ancho; alto = m.alto; medir = !!m.diag;
      const tInicio = performance.now();
      lienzo.addEventListener('webglcontextlost', () => { med.perdido++; avisarError('se perdio el contexto de video'); });
      /* La letra de los textos de la escena. Si no llega, se dibuja con la del sistema. */
      try {
        if (self.FontFace && self.fonts) {
          const cara = new FontFace('Montserrat', 'url(' + m.fuente + ')', { weight: '100 900' });
          await cara.load();
          self.fonts.add(cara);
        }
      } catch (sinLetra) { /* sigue con la del sistema */ }
      const blob = await (await fetch(m.logo)).blob();
      logo = await createImageBitmap(blob, { imageOrientation: 'flipY', premultiplyAlpha: 'none' });
      med.armado.letraYLogo = Math.round(performance.now() - tInicio);
      await crear();
      med.armado.total = Math.round(performance.now() - tInicio);
      self.postMessage({ tipo: 'listo' });
      if (medir) {
        let gl = null, tarjeta = '';
        try { gl = escena.renderer.getContext(); const x = gl.getExtension('WEBGL_debug_renderer_info'); tarjeta = x ? String(gl.getParameter(x.UNMASKED_RENDERER_WEBGL)) : ''; } catch (e) { /* sin dato */ }
        setInterval(() => {
          self.postMessage({ tipo: 'diag', cuadros: med.cuadros, msMedio: med.cuadros ? med.suma / med.cuadros : 0, msPeor: med.peor,
            msConTarjeta: med.nGpu ? med.gpu / med.nGpu : 0, armado: med.armado, perdido: med.perdido, tarjeta, tam: [ancho, alto],
            forma: escena ? escena.forma : '', raf: !!self.requestAnimationFrame });
          med.cuadros = 0; med.suma = 0; med.peor = 0; med.gpu = 0; med.nGpu = 0;
        }, 1000);
      }
    } else if (m.tipo === 'p') {
      avance = m.p;
      pintarPronto();
    } else if (m.tipo === 'tamano' && lienzo) {
      const cambiaForma = formaDe(m.ancho, m.alto) !== formaDe(ancho, alto);
      ancho = m.ancho; alto = m.alto;
      if (cambiaForma || !escena) await crear();
      else { escena.redimensionar(ancho, alto); pintar(); }
    }
  } catch (err) { avisarError(err); }
};
