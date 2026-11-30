/* Pagina de la herramienta: dibuja la escena FUERA DE LINEA, con pasada de resplandor, para sacar
   los cuadros de respaldo y las imagenes fijas. `window.pintar(p)` dibuja un cuadro y
   `renderizar.py` los saca uno por uno. La escena esta en nucleo.js.

   Ver a mano:  escena.html?forma=movil   |   escena.html?forma=escritorio
*/
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { crearEscena } from './nucleo.js';

const consulta = new URLSearchParams(location.search);
const FORMA = consulta.get('forma') === 'escritorio' ? 'escritorio' : 'movil';
const SS = Number(consulta.get('ss') || 1);
const [ANCHO, ALTO] = FORMA === 'movil' ? [720, 1280] : [1440, 810];

function imagen(src) {
  return new Promise((ok, mal) => { const im = new Image(); im.onload = () => ok(im); im.onerror = mal; im.src = src; });
}

async function armar() {
  await Promise.all(['500', '600', '700', '800', '900'].map((peso) => document.fonts.load(`${peso} 20px Montserrat`)));
  const [logo, silueta] = await Promise.all([imagen('./fuentes/logo.png'), fetch('./fuentes/logo-silueta.json').then((r) => r.json())]);
  let compositor = null, brillo = null;
  const nucleo = await crearEscena({
    lienzo: document.getElementById('lienzo'), ancho: ANCHO * SS, alto: ALTO * SS, forma: FORMA, vivo: false, k: 3,
    logo, silueta,
    nuevoLienzo: (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; },
    alRenderizar: (datos) => {
      if (!compositor) return;                    // el primer pintado, antes de armar la pasada, no se usa
      brillo.strength = 0.5 + 0.25 * datos.escaneando;
      compositor.render();
    },
  });
  compositor = new EffectComposer(nucleo.renderer);
  compositor.addPass(new RenderPass(nucleo.escena, nucleo.camara));
  brillo = new UnrealBloomPass(new THREE.Vector2(ANCHO * SS, ALTO * SS), 0.55, 0.75, 1.7);
  compositor.addPass(brillo);
  compositor.addPass(new OutputPass());
  return nucleo.pintar;
}

window.listo = armar().then((pintar) => {
  window.pintar = pintar;
  const barra = document.getElementById('p');
  const valor = document.getElementById('valor');
  barra.value = Number(consulta.get('p') || 0);
  const al = () => { valor.textContent = 'p = ' + Number(barra.value).toFixed(3); pintar(Number(barra.value)); };
  barra.addEventListener('input', al);
  al();
  return true;
});
