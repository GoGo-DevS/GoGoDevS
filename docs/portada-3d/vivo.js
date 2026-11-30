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
    escena.pintar(avance);
  } finally { creando = false; }
}

function pintarPronto() {
  if (pendiente) return;
  pendiente = alCuadro(() => { pendiente = 0; if (escena && !creando) escena.pintar(avance); });
}

self.onmessage = async (e) => {
  const m = e.data;
  try {
    if (m.tipo === 'iniciar') {
      lienzo = m.lienzo; ancho = m.ancho; alto = m.alto;
      lienzo.addEventListener('webglcontextlost', () => avisarError('se perdio el contexto de video'));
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
      await crear();
      self.postMessage({ tipo: 'listo' });
    } else if (m.tipo === 'p') {
      avance = m.p;
      pintarPronto();
    } else if (m.tipo === 'tamano' && lienzo) {
      const cambiaForma = formaDe(m.ancho, m.alto) !== formaDe(ancho, alto);
      ancho = m.ancho; alto = m.alto;
      if (cambiaForma || !escena) await crear();
      else { escena.redimensionar(ancho, alto); escena.pintar(avance); }
    }
  } catch (err) { avisarError(err); }
};
