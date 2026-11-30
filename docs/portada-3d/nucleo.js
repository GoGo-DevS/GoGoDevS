/* Nucleo de la escena 3D de la portada de gogodevs.cl.

   crearEscena(op) arma la escena sobre el lienzo que le pasen y devuelve pintar(p): cada
   cuadro es una funcion PURA del avance p (0 a 1), sin reloj ni azar sin semilla.

   No toca el documento: los lienzos 2D de las texturas los crea op.nuevoLienzo, asi el mismo
   codigo corre en la pagina de la herramienta (escena.js, render fuera de linea con resplandor)
   y dentro de un worker con OffscreenCanvas (vivo.js, la portada dibujada en vivo).

   La historia, en tres fases:
     1. una pyme con la web rota (el boton de llamar no marca, el de comprar da error)
     2. GoGoDevS la arregla (el logo la recorre y cada pieza vuelve a su lugar)
     3. los clientes escriben por WhatsApp

   Los tiempos de TIEMPOS se repiten en assets/js/portada-3d.js (los textos de cada fase):
   si se mueve uno aca, se mueve alla.

   op: { lienzo, ancho, alto, forma: 'movil' | 'escritorio', vivo, k, logo, logoVolteado,
         silueta, nuevoLienzo(w, h), alRenderizar(datos) }
*/
import * as THREE from 'three';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

export async function crearEscena(op) {
const FORMA = op.forma === 'escritorio' ? 'escritorio' : 'movil';
const MOVIL = FORMA === 'movil';

/* ---------- tiempos de la historia (fraccion del scroll) ---------- */
const TIEMPOS = {
  toqueLlamar: 0.145, errorLlamar: 0.172,
  toqueComprar: 0.212, errorComprar: 0.240,
  colapso: [0.27, 0.36],
  logoEntra: [0.36, 0.445],
  escaner: [0.445, 0.62],
  logoSella: [0.62, 0.685],
  toqueWa: 0.69,
  burbujas: 0.718, pasoBurbuja: 0.021, durBurbuja: 0.08,
  final: [0.92, 1.0],
};

/* ---------- utilidades ---------- */
const limita = (x) => Math.min(1, Math.max(0, x));
const tramo = (p, a, b) => limita((p - a) / (b - a));
const suave = (t) => t * t * (3 - 2 * t);
const frena = (t) => 1 - Math.pow(1 - t, 3);
const mezcla = (a, b, t) => a + (b - a) * t;
const pulso = (p, centro, ancho) => Math.exp(-Math.pow((p - centro) / ancho, 2));
const GRADOS = Math.PI / 180;

function clave(tabla, p) {
  if (p <= tabla[0][0]) return tabla[0][1];
  for (let i = 1; i < tabla.length; i++) {
    if (p <= tabla[i][0]) {
      const [p0, a] = tabla[i - 1];
      const [p1, b] = tabla[i];
      const t = suave((p - p0) / (p1 - p0));
      const r = {};
      for (const k in a) r[k] = mezcla(a[k], b[k], t);
      return r;
    }
  }
  return tabla[tabla.length - 1][1];
}

function azar(semilla) {
  let a = semilla >>> 0;
  return () => {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/* ---------- encuadres por forma ---------- */
const CAMARA = MOVIL ? [
  [0.00, { d: 13.6, tx: 0, ty: 2.45 }],
  [0.06, { d: 13.6, tx: 0, ty: 2.45 }],
  [0.13, { d: 10.8, tx: 0, ty: 0.62 }],
  [0.27, { d: 10.8, tx: 0, ty: 0.62 }],
  [0.36, { d: 11.6, tx: 0, ty: 0.75 }],
  [0.445, { d: 13.4, tx: 0, ty: 1.85 }],
  [0.62, { d: 13.4, tx: 0, ty: 1.85 }],
  [0.70, { d: 12.6, tx: 0, ty: 1.2 }],
  [0.92, { d: 13.0, tx: 0, ty: 1.25 }],
  [1.00, { d: 18.8, tx: 0, ty: -4.0 }],
] : [
  [0.00, { d: 9.7, tx: -1.9, ty: 0.12 }],
  [0.06, { d: 9.7, tx: -1.9, ty: 0.12 }],
  [0.13, { d: 8.3, tx: -1.9, ty: 0.0 }],
  [0.27, { d: 8.3, tx: -1.9, ty: 0.0 }],
  [0.36, { d: 9.0, tx: -2.0, ty: 0.1 }],
  [0.445, { d: 9.9, tx: -1.55, ty: 0.3 }],
  [0.62, { d: 9.9, tx: -1.55, ty: 0.3 }],
  [0.70, { d: 9.7, tx: -2.05, ty: 0.15 }],
  [0.92, { d: 9.9, tx: -2.05, ty: 0.15 }],
  [1.00, { d: 12.6, tx: 2.8, ty: 0.0 }],
];

const GIRO = [
  [0.00, { ry: MOVIL ? -24 : -30, rx: 9, rz: -3 }],
  [0.06, { ry: MOVIL ? -24 : -30, rx: 9, rz: -3 }],
  [0.13, { ry: -8, rx: 2, rz: 0 }],
  [0.27, { ry: -8, rx: 2, rz: 0 }],
  [0.36, { ry: 27, rx: 7, rz: 2 }],
  [0.445, { ry: 21, rx: 5, rz: 1 }],
  [0.62, { ry: -13, rx: 3, rz: 0 }],
  [0.70, { ry: -10, rx: 2, rz: 0 }],
  [0.92, { ry: -20, rx: 6, rz: -1 }],
  [1.00, { ry: -28, rx: 9, rz: -3 }],
];

const LOGO = MOVIL ? {
  ancho: 1.3,
  /* portada: asoma sobre el telefono; fase 1: escondido detras; fase 2: sale a trabajar */
  cresta: new THREE.Vector3(0.15, 1.35, -7),
  escalaCresta: 2.35,
  oculto: new THREE.Vector3(0, 0.1, -1.3),
  escalaOculto: 0.8,
  puesto: new THREE.Vector3(0, 2.52, -0.3),
  sello: new THREE.Vector3(0.6, 1.42, 0.14),
  escalaSello: 0.46,
} : {
  ancho: 1.6,
  cresta: new THREE.Vector3(2.5, 1.0, -3),
  escalaCresta: 1.2,
  oculto: new THREE.Vector3(0, 0.1, -1.3),
  escalaOculto: 0.66,
  puesto: new THREE.Vector3(1.9, 1.15, -0.45),
  sello: new THREE.Vector3(0.6, 1.42, 0.14),
  escalaSello: 0.42,
};

const MENSAJES = [
  'Hola! Vi su página',
  'Tienen stock?',
  'Quiero cotizar',
  'Hacen envíos?',
  'Me agendan el sábado?',
  'Cuánto sale?',
  'Lo quiero',
  'Atienden hoy?',
  'Buenas! Una consulta',
];
/* Donde queda cada burbuja (x, y, z respecto del telefono) y su giro. */
const PUESTOS = MOVIL ? [
  [-0.42, 2.25, 0.5, 6], [0.5, 1.82, 0.95, -7], [-0.5, 1.36, 1.25, 5],
  [0.52, 0.9, 0.7, -5], [-0.46, 0.42, 1.05, 8], [0.5, -0.05, 0.85, -6],
  [-0.5, -0.5, 0.6, 4], [0.45, -0.95, 1.1, -8], [-0.3, 2.72, 0.2, 3],
] : [
  [-1.9, 1.35, 0.7, 9], [1.45, 0.95, 0.7, -8], [-1.65, 0.3, 1.3, 6],
  [1.5, -0.3, 0.5, -5], [-2.0, -0.75, 0.9, 10], [1.4, 1.8, 0.2, -6],
  [-1.25, 1.85, 0.4, 4], [1.45, -1.3, 0.8, -9], [-1.7, -1.65, 0.5, 7],
];

/* ---------- render ---------- */
const lienzo = op.lienzo;
/* En vivo: suavizado del propio lienzo (MSAA). Fuera de linea se dibuja al doble y se achica. */
const renderer = new THREE.WebGLRenderer({ canvas: lienzo, antialias: !!op.vivo, preserveDrawingBuffer: !op.vivo, powerPreference: 'high-performance' });
renderer.setPixelRatio(1);
renderer.setSize(op.ancho, op.alto, false);
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
renderer.localClippingEnabled = true;

const escena = new THREE.Scene();
const FONDO = new THREE.Color(0x0a1428);
escena.background = FONDO.clone();
escena.fog = new THREE.FogExp2(0x0a1428, 0.032);
const pmrem = new THREE.PMREMGenerator(renderer);
escena.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
escena.environmentIntensity = 0.5;

const camara = new THREE.PerspectiveCamera(30, op.ancho / op.alto, 0.1, 120);
const datos = { escaneando: 0 };       // lo que le sirve a quien renderiza por fuera (el resplandor)

/* ---------- lienzos 2D para las texturas ---------- */
const K = op.k || 3;               // px de textura por px de diseño
const S = 1.38 / 360;              // unidades 3D por px de diseño (la pantalla mide 360 x 778)
const MAX_ANISO = renderer.capabilities.getMaxAnisotropy();

function textura(w, h, dibujar, escala = K) {
  const c = op.nuevoLienzo(Math.round(w * escala), Math.round(h * escala));
  const ctx = c.getContext('2d');
  ctx.scale(escala, escala);
  dibujar(ctx, w, h);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = MAX_ANISO;
  return t;
}
function caja(ctx, x, y, w, h, r) { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); }
function icono(ctx, d, x, y, tam, color) {
  ctx.save(); ctx.translate(x, y); ctx.scale(tam / 24, tam / 24);
  ctx.fillStyle = color; ctx.fill(new Path2D(d)); ctx.restore();
}
function texto(ctx, s, x, y, fuente, color, alineado = 'left') {
  ctx.font = fuente; ctx.fillStyle = color; ctx.textAlign = alineado; ctx.textBaseline = 'middle';
  ctx.fillText(s, x, y);
}
/* Iconos Material (Apache 2.0) y el de WhatsApp que ya usa el sitio. */
const I_FONO = 'M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z';
const I_ROTA = 'M21 5v6.59l-3-3.01-4 4.01-4-4-4 4-3-3.01V5c0-1.1.9-2 2-2h14c1.1 0 2 .9 2 2zm-3 6.42l3 3.01V19c0 1.1-.9 2-2 2H5c-1.1 0-2-.9-2-2v-6.58l3 2.99 4-4 4 4 4-3.99z';
const I_CARRO = 'M7 18c-1.1 0-1.99.9-1.99 2S5.9 22 7 22s2-.9 2-2-.9-2-2-2zM1 2v2h2l3.6 7.59-1.35 2.45c-.16.28-.25.61-.25.96 0 1.1.9 2 2 2h12v-2H7.42c-.14 0-.25-.11-.25-.25l.03-.12.9-1.63h7.45c.75 0 1.41-.41 1.75-1.03l3.58-6.49c.08-.14.12-.31.12-.48 0-.55-.45-1-1-1H5.21l-.94-2H1zm16 16c-1.1 0-1.99.9-1.99 2s.89 2 1.99 2 2-.9 2-2-.9-2-2-2z';
const I_WA = 'M20.52 3.48A11.86 11.86 0 0 0 12.06 0C5.5 0 .16 5.34.16 11.9c0 2.1.55 4.15 1.58 5.96L0 24l6.32-1.66a11.86 11.86 0 0 0 5.74 1.47h.01c6.56 0 11.9-5.34 11.9-11.9 0-3.18-1.24-6.17-3.45-8.43Zm-8.46 18.3h-.01a9.88 9.88 0 0 1-5.03-1.37l-.36-.21-3.75.98 1-3.65-.24-.38a9.83 9.83 0 0 1-1.51-5.25c0-5.46 4.44-9.9 9.91-9.9 2.64 0 5.13 1.03 7 2.9a9.83 9.83 0 0 1 2.9 7c0 5.46-4.45 9.88-9.91 9.88Zm5.43-7.42c-.3-.15-1.77-.87-2.05-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.95 1.17-.17.2-.35.22-.65.08-.3-.15-1.27-.47-2.41-1.5-.89-.8-1.49-1.8-1.67-2.1-.17-.3-.02-.46.13-.61.14-.14.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.02-.52-.08-.15-.67-1.62-.92-2.22-.24-.58-.49-.5-.67-.5h-.57c-.2 0-.52.07-.8.37-.27.3-1.05 1.02-1.05 2.48 0 1.47 1.08 2.88 1.23 3.08.15.2 2.11 3.22 5.12 4.52.71.3 1.27.49 1.7.63.72.23 1.38.2 1.9.12.58-.09 1.77-.72 2.02-1.42.25-.7.25-1.3.18-1.42-.08-.12-.28-.2-.58-.35Z';
const I_CHECK = 'M9 16.17 4.83 12l-1.42 1.41L9 19 21 7l-1.41-1.41z';

const VIEJA = "'Times New Roman', Times, serif";
const ARIAL = 'Arial, Helvetica, sans-serif';
const NUEVA = 'Montserrat, system-ui, sans-serif';

/* ----- la web VIEJA (rota) ----- */
function botonViejo(ctx, w, h, etiqueta, ic) {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, '#f1f1ee'); g.addColorStop(1, '#b9b8b2');
  caja(ctx, 1.5, 1.5, w - 3, h - 3, 4); ctx.fillStyle = g; ctx.fill();
  ctx.lineWidth = 2; ctx.strokeStyle = '#6f6e69'; ctx.stroke();
  icono(ctx, ic, w / 2 - 92, h / 2 - 13, 26, '#2b2b2b');
  texto(ctx, etiqueta, w / 2 + 14, h / 2 + 1, `bold 23px ${ARIAL}`, '#1c1c1c', 'center');
}
function botonError(ctx, w, h, etiqueta) {
  const g = ctx.createLinearGradient(0, 0, 0, h);
  g.addColorStop(0, '#ef4444'); g.addColorStop(1, '#b91c1c');
  caja(ctx, 1.5, 1.5, w - 3, h - 3, 4); ctx.fillStyle = g; ctx.fill();
  ctx.lineWidth = 2; ctx.strokeStyle = '#7f1d1d'; ctx.stroke();
  texto(ctx, etiqueta, w / 2, h / 2 + 1, `bold 22px ${ARIAL}`, '#ffffff', 'center');
}
function fichaVieja(n) {
  return (ctx, w, h) => {
    caja(ctx, 1, 1, w - 2, h - 2, 2); ctx.fillStyle = '#c9c6bd'; ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = '#8f8c84'; ctx.stroke();
    ctx.fillStyle = '#b3b0a7'; ctx.fillRect(10, 10, w - 20, 92);
    icono(ctx, I_ROTA, w / 2 - 20, 36, 40, '#77746c');
    texto(ctx, `Producto ${n}`, w / 2, 124, `bold 17px ${VIEJA}`, '#26241f', 'center');
    texto(ctx, 'Consultar precio', w / 2, 150, `15px ${VIEJA}`, '#1a1acc', 'center');
    ctx.fillStyle = '#1a1acc'; ctx.fillRect(w / 2 - 50, 159, 100, 1);
  };
}
const PIEZAS_VIEJAS = [
  { id: 'vcab', x: 0, y: 0, w: 360, h: 100, suelta: [-4, 0.11, 0.0, -0.03], dibujar: (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, 0, 74);
    g.addColorStop(0, '#8793ad'); g.addColorStop(1, '#55627f');
    caja(ctx, 0, 0, w, h, [44, 44, 0, 0]); ctx.fillStyle = g; ctx.fill();
    ctx.fillStyle = '#c7ccd8'; ctx.fillRect(0, 74, w, 26);
    ctx.shadowColor = 'rgba(0,0,0,.5)'; ctx.shadowOffsetY = 2; ctx.shadowBlur = 0;
    texto(ctx, 'Mi Negocio', w / 2, 51, `bold 31px ${VIEJA}`, '#ffffff', 'center');
    ctx.shadowColor = 'transparent';
    texto(ctx, 'Inicio  |  Productos  |  Contacto', w / 2, 87, `15px ${VIEJA}`, '#1a1acc', 'center');
  } },
  { id: 'vbanner', x: 16, y: 110, w: 328, h: 148, suelta: [6, 0.24, 0.05, -0.06], dibujar: (ctx, w, h) => {
    ctx.fillStyle = '#bdbab2'; ctx.fillRect(0, 0, w, h);
    ctx.lineWidth = 3; ctx.strokeStyle = '#8f8c84'; ctx.strokeRect(1.5, 1.5, w - 3, h - 3);
    icono(ctx, I_ROTA, w / 2 - 30, 34, 60, '#7b7870');
    texto(ctx, 'portada.jpg', w / 2, 116, `15px ${ARIAL}`, '#5c5a54', 'center');
  } },
  { id: 'vtexto', x: 16, y: 266, w: 328, h: 74, suelta: [-2, 0.07, 0.0, -0.02], dibujar: (ctx, w) => {
    texto(ctx, 'Bienvenidos a nuestra página', w / 2, 22, `bold 21px ${VIEJA}`, '#26241f', 'center');
    texto(ctx, 'Atendemos de lunes a viernes', w / 2, 52, `16px ${VIEJA}`, '#4a4840', 'center');
  } },
  { id: 'vllamar', x: 16, y: 350, w: 328, h: 62, suelta: [-9, 0.32, -0.08, -0.1], dibujar: (ctx, w, h) => botonViejo(ctx, w, h, 'Llamar ahora', I_FONO),
    error: (ctx, w, h) => botonError(ctx, w, h, 'No se pudo llamar') },
  { id: 'vprod1', x: 16, y: 426, w: 158, h: 172, suelta: [12, 0.17, -0.03, -0.14], dibujar: fichaVieja(1) },
  { id: 'vprod2', x: 186, y: 426, w: 158, h: 172, suelta: [-7, 0.28, 0.06, -0.05], dibujar: fichaVieja(2) },
  { id: 'vcomprar', x: 16, y: 612, w: 328, h: 62, suelta: [5, 0.21, 0.03, -0.12], dibujar: (ctx, w, h) => botonViejo(ctx, w, h, 'Comprar', I_CARRO),
    error: (ctx, w, h) => botonError(ctx, w, h, 'Error 404') },
  { id: 'vpie', x: 16, y: 688, w: 328, h: 70, suelta: [-3, 0.06, 0.0, -0.04], dibujar: (ctx, w) => {
    texto(ctx, 'Sitio en construcción', w / 2, 20, `italic 16px ${VIEJA}`, '#4a4840', 'center');
    texto(ctx, '© 2014 Todos los derechos reservados', w / 2, 46, `13px ${VIEJA}`, '#6b6860', 'center');
  } },
];

/* ----- la web NUEVA (arreglada) ----- */
function fichaNueva(titulo, precio, c1, c2) {
  return (ctx, w, h) => {
    caja(ctx, 0.5, 0.5, w - 1, h - 1, 16); ctx.fillStyle = '#fbfcfe'; ctx.fill();
    ctx.lineWidth = 1; ctx.strokeStyle = '#dbe2ee'; ctx.stroke();
    const g = ctx.createLinearGradient(0, 8, w, 104);
    g.addColorStop(0, c1); g.addColorStop(1, c2);
    caja(ctx, 8, 8, w - 16, 96, 11); ctx.fillStyle = g; ctx.fill();
    ctx.save(); caja(ctx, 8, 8, w - 16, 96, 11); ctx.clip();
    ctx.fillStyle = 'rgba(255,255,255,.26)'; ctx.beginPath(); ctx.arc(w - 30, 92, 44, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,.9)'; caja(ctx, 30, 36, 58, 58, 12); ctx.fill();
    ctx.restore();
    texto(ctx, titulo, 12, 124, `600 14px ${NUEVA}`, '#3b4a66');
    texto(ctx, precio, 12, 152, `800 19px ${NUEVA}`, '#0a1428');
    ctx.fillStyle = '#2563eb'; ctx.beginPath(); ctx.arc(w - 26, 150, 15, 0, 7); ctx.fill();
    ctx.fillStyle = '#fff'; ctx.fillRect(w - 33, 148.5, 14, 3); ctx.fillRect(w - 27.5, 143, 3, 14);
  };
}
const PIEZAS_NUEVAS = [
  { id: 'ncab', x: 0, y: 0, w: 360, h: 100, z: 0, dibujar: (ctx, w, h) => {
    caja(ctx, 0, 0, w, h, [44, 44, 0, 0]); ctx.fillStyle = '#fbfcfe'; ctx.fill();
    ctx.fillStyle = '#e3e8f2'; ctx.fillRect(0, h - 1, w, 1);
    const g = ctx.createLinearGradient(20, 50, 54, 84);
    g.addColorStop(0, '#ffb627'); g.addColorStop(1, '#ff8f1f');
    caja(ctx, 20, 50, 34, 34, 10); ctx.fillStyle = g; ctx.fill();
    texto(ctx, 'Tu Negocio', 66, 68, `800 23px ${NUEVA}`, '#0a1428');
    ctx.fillStyle = '#0a1428';
    for (let i = 0; i < 3; i++) { caja(ctx, w - 48, 58 + i * 8, 26, 3.4, 2); ctx.fill(); }
  } },
  { id: 'nhero', x: 16, y: 112, w: 328, h: 216, z: 1, dibujar: (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, w, h);
    g.addColorStop(0, '#0f2a5f'); g.addColorStop(1, '#2563eb');
    caja(ctx, 0, 0, w, h, 22); ctx.fillStyle = g; ctx.fill();
    ctx.save(); caja(ctx, 0, 0, w, h, 22); ctx.clip();
    ctx.fillStyle = '#ffb627'; ctx.beginPath(); ctx.arc(w - 38, 46, 74, 0, 7); ctx.fill();
    ctx.fillStyle = 'rgba(255,255,255,.14)'; ctx.beginPath(); ctx.arc(w - 96, h + 16, 96, 0, 7); ctx.fill();
    ctx.restore();
    texto(ctx, 'Tu negocio,', 20, 112, `800 29px ${NUEVA}`, '#ffffff');
    texto(ctx, 'bien mostrado', 20, 146, `800 29px ${NUEVA}`, '#ffffff');
    texto(ctx, 'Rápido y claro en el celular', 20, 184, `600 15px ${NUEVA}`, '#cfe0ff');
  } },
  { id: 'nllamar', x: 16, y: 342, w: 158, h: 64, z: 2, dibujar: (ctx, w, h) => {
    caja(ctx, 0, 0, w, h, 18); ctx.fillStyle = '#0a1428'; ctx.fill();
    icono(ctx, I_FONO, 22, h / 2 - 12, 24, '#ffffff');
    texto(ctx, 'Llamar', 56, h / 2 + 1, `700 21px ${NUEVA}`, '#ffffff');
  } },
  { id: 'nwa', x: 186, y: 342, w: 158, h: 64, z: 3, dibujar: (ctx, w, h) => {
    caja(ctx, 0, 0, w, h, 18); ctx.fillStyle = '#22c55e'; ctx.fill();
    icono(ctx, I_WA, 13, h / 2 - 12, 24, '#052e16');
    texto(ctx, 'WhatsApp', 44, h / 2 + 1, `800 19px ${NUEVA}`, '#052e16');
  } },
  { id: 'nprod1', x: 16, y: 422, w: 158, h: 180, z: 1, dibujar: fichaNueva('Producto estrella', '$12.990', '#ffb627', '#ff7a1a') },
  { id: 'nprod2', x: 186, y: 422, w: 158, h: 180, z: 2, dibujar: fichaNueva('El más pedido', '$8.490', '#38bdf8', '#2563eb') },
  { id: 'ncomprar', x: 16, y: 618, w: 328, h: 64, z: 3, dibujar: (ctx, w, h) => {
    caja(ctx, 0, 0, w, h, 18); ctx.fillStyle = '#ffb627'; ctx.fill();
    icono(ctx, I_CARRO, w / 2 - 78, h / 2 - 13, 26, '#0a1428');
    texto(ctx, 'Comprar', w / 2 + 16, h / 2 + 1, `800 22px ${NUEVA}`, '#0a1428', 'center');
  } },
  { id: 'npie', x: 16, y: 696, w: 328, h: 60, z: 0, dibujar: (ctx, w) => {
    icono(ctx, I_CHECK, 34, 16, 20, '#16a34a');
    texto(ctx, 'Pago seguro', 60, 27, `600 14px ${NUEVA}`, '#3b4a66');
    icono(ctx, I_CHECK, 178, 16, 20, '#16a34a');
    texto(ctx, 'Envíos a Chile', 204, 27, `600 14px ${NUEVA}`, '#3b4a66');
  } },
];

/* ---------- geometria comun ---------- */
function redondeada(w, h, r) {
  const s = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.absarc(x + w - r, y + r, r, -Math.PI / 2, 0, false);
  s.lineTo(x + w, y + h - r); s.absarc(x + w - r, y + h - r, r, 0, Math.PI / 2, false);
  s.lineTo(x + r, y + h); s.absarc(x + r, y + h - r, r, Math.PI / 2, Math.PI, false);
  s.lineTo(x, y + r); s.absarc(x + r, y + r, r, Math.PI, Math.PI * 1.5, false);
  return s;
}
function lugar(def) {
  return new THREE.Vector3((def.x + def.w / 2 - 180) * S, (389 - (def.y + def.h / 2)) * S, 0);
}

/* Planos de corte del escaner, en el espacio del telefono; se pasan al mundo en cada cuadro. */
const corteViejoLocal = new THREE.Plane(new THREE.Vector3(0, -1, 0), 0);
const corteNuevoLocal = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0);
const corteViejo = new THREE.Plane();
const corteNuevo = new THREE.Plane();

let pintar = () => {};

async function armar() {
  const silueta = op.silueta;
  const texLogo = new THREE.Texture(op.logo);
  /* Un ImageBitmap no se puede voltear al subirlo a la tarjeta: quien llama lo entrega ya volteado. */
  if (op.logoVolteado) texLogo.flipY = false;
  texLogo.needsUpdate = true;
  texLogo.colorSpace = THREE.SRGBColorSpace;
  texLogo.anisotropy = MAX_ANISO;

  /* ----- piso y ambiente ----- */
  const texGrilla = textura(128, 128, (ctx, w, h) => {
    ctx.strokeStyle = 'rgba(120,160,255,1)'; ctx.lineWidth = 1.6;
    ctx.strokeRect(0, 0, w, h);
  }, 2);
  texGrilla.wrapS = texGrilla.wrapT = THREE.RepeatWrapping;
  texGrilla.repeat.set(70, 70);
  const piso = new THREE.Mesh(new THREE.PlaneGeometry(140, 140),
    new THREE.MeshBasicMaterial({ map: texGrilla, transparent: true, opacity: 0.2, depthWrite: false }));
  piso.rotation.x = -Math.PI / 2; piso.position.y = -2.45;
  escena.add(piso);

  const texHalo = textura(256, 256, (ctx, w, h) => {
    const g = ctx.createRadialGradient(w / 2, h / 2, 0, w / 2, h / 2, w / 2);
    g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.35, 'rgba(255,255,255,.35)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  }, 1);
  const haloPiso = new THREE.Mesh(new THREE.PlaneGeometry(11, 11),
    new THREE.MeshBasicMaterial({ map: texHalo, transparent: true, opacity: 0.5, depthWrite: false, blending: THREE.AdditiveBlending, color: 0x2563eb }));
  haloPiso.rotation.x = -Math.PI / 2; haloPiso.position.y = -2.44;
  escena.add(haloPiso);
  /* Resplandor detras del telefono: lo separa del fondo. */
  const haloFondo = new THREE.Mesh(new THREE.PlaneGeometry(9, 9),
    new THREE.MeshBasicMaterial({ map: texHalo, transparent: true, opacity: 0.32, depthWrite: false, blending: THREE.AdditiveBlending, color: 0x2563eb, fog: false }));
  haloFondo.position.set(0, 0.2, -2.2);
  escena.add(haloFondo);

  /* Polvo en el aire, con semilla: el mismo en cada corrida. */
  const r = azar(20261130);
  const N_POLVO = 260;
  const posPolvo = new Float32Array(N_POLVO * 3);
  const basePolvo = new Float32Array(N_POLVO * 3);
  const colPolvo = new Float32Array(N_POLVO * 3);
  const paleta = [new THREE.Color(0x60a5fa), new THREE.Color(0xffb627), new THREE.Color(0xdbeafe)];
  for (let i = 0; i < N_POLVO; i++) {
    basePolvo[i * 3] = (r() - 0.5) * 18;
    basePolvo[i * 3 + 1] = -2.2 + r() * 9;
    basePolvo[i * 3 + 2] = -9 + r() * 14;
    const c = paleta[r() < 0.62 ? 0 : (r() < 0.6 ? 1 : 2)];
    const f = 0.35 + r() * 0.65;
    colPolvo[i * 3] = c.r * f; colPolvo[i * 3 + 1] = c.g * f; colPolvo[i * 3 + 2] = c.b * f;
  }
  const geoPolvo = new THREE.BufferGeometry();
  geoPolvo.setAttribute('position', new THREE.BufferAttribute(posPolvo, 3));
  geoPolvo.setAttribute('color', new THREE.BufferAttribute(colPolvo, 3));
  const polvo = new THREE.Points(geoPolvo, new THREE.PointsMaterial({ size: 0.09, map: texHalo, transparent: true, opacity: 0.8, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true, sizeAttenuation: true }));
  escena.add(polvo);

  /* ----- luces ----- */
  const llave = new THREE.DirectionalLight(0xdbe7ff, 2.6); llave.position.set(-4, 6, 7); escena.add(llave);
  const relleno = new THREE.DirectionalLight(0x4f7cff, 1.1); relleno.position.set(5, 2, 4); escena.add(relleno);
  const contra = new THREE.PointLight(0xffb627, 70, 0, 2); contra.position.set(3.2, 2.6, -2.4); escena.add(contra);
  const alarma = new THREE.PointLight(0xff3b30, 0, 0, 2); alarma.position.set(0, 0.2, 2.2); escena.add(alarma);
  const luzEscaner = new THREE.PointLight(0x4da3ff, 0, 0, 2); escena.add(luzEscaner);
  const luzVerde = new THREE.PointLight(0x35e07a, 0, 0, 2); luzVerde.position.set(0, 0.8, 2.6); escena.add(luzVerde);

  /* ----- telefono ----- */
  const telefono = new THREE.Group();
  escena.add(telefono);
  const geoCuerpo = new THREE.ExtrudeGeometry(redondeada(1.5, 3.1, 0.25), { depth: 0.11, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.022, bevelSegments: 5, curveSegments: 28 });
  geoCuerpo.translate(0, 0, -0.055);
  const cuerpo = new THREE.Mesh(geoCuerpo, new THREE.MeshPhysicalMaterial({ color: 0x1b2438, metalness: 0.88, roughness: 0.26, clearcoat: 0.7, clearcoatRoughness: 0.18 }));
  telefono.add(cuerpo);
  const marco = new THREE.Mesh(new THREE.ShapeGeometry(redondeada(1.46, 3.06, 0.225), 28), new THREE.MeshBasicMaterial({ color: 0x04070d }));
  marco.position.z = 0.0815; telefono.add(marco);

  const pantalla = new THREE.Group();
  pantalla.position.z = 0.083;
  telefono.add(pantalla);
  const geoPantalla = new THREE.ShapeGeometry(redondeada(1.38, 2.98, 0.185), 28);
  const fondoViejo = new THREE.Mesh(geoPantalla, new THREE.MeshBasicMaterial({ color: 0xd6d2c8, clippingPlanes: [corteViejo] }));
  const fondoNuevo = new THREE.Mesh(geoPantalla, new THREE.MeshBasicMaterial({ color: 0xeef2f9, clippingPlanes: [corteNuevo] }));
  fondoNuevo.position.z = 0.0002;
  pantalla.add(fondoViejo, fondoNuevo);
  const tinteRojo = new THREE.Mesh(geoPantalla, new THREE.MeshBasicMaterial({ color: 0xff2d2d, transparent: true, opacity: 0, depthWrite: false, clippingPlanes: [corteViejo] }));
  tinteRojo.position.z = 0.0006; tinteRojo.renderOrder = 5;
  pantalla.add(tinteRojo);
  const isla = new THREE.Mesh(new THREE.ShapeGeometry(redondeada(0.34, 0.085, 0.042), 12), new THREE.MeshBasicMaterial({ color: 0x04070d }));
  isla.position.set(0, 1.385, 0.42); isla.renderOrder = 900;
  pantalla.add(isla);
  isla.position.z = 0.0012;

  const texSombra = textura(128, 128, (ctx, w, h) => {
    ctx.shadowColor = 'rgba(0,0,0,1)'; ctx.shadowBlur = 22; ctx.fillStyle = '#000';
    caja(ctx, 26, 26, w - 52, h - 52, 10); ctx.fill();
  }, 1);

  function crearPieza(def, corte) {
    const mat = new THREE.MeshBasicMaterial({ map: textura(def.w, def.h, def.dibujar), transparent: true, depthWrite: false, clippingPlanes: [corte] });
    const malla = new THREE.Mesh(new THREE.PlaneGeometry(def.w * S, def.h * S), mat);
    const base = lugar(def);
    malla.position.copy(base);
    const sombra = new THREE.Mesh(new THREE.PlaneGeometry(def.w * S * 1.3, def.h * S * 1.5),
      new THREE.MeshBasicMaterial({ map: texSombra, transparent: true, opacity: 0, depthWrite: false, clippingPlanes: [corte] }));
    sombra.position.copy(base);
    pantalla.add(sombra, malla);
    const pieza = { def, malla, sombra, base, mat };
    if (def.error) pieza.texError = textura(def.w, def.h, def.error);
    pieza.texNormal = mat.map;
    return pieza;
  }
  const viejas = PIEZAS_VIEJAS.map((d) => crearPieza(d, corteViejo));
  const nuevas = PIEZAS_NUEVAS.map((d) => crearPieza(d, corteNuevo));
  const porId = Object.fromEntries([...viejas, ...nuevas].map((x) => [x.def.id, x]));

  /* Marcas de error: una X roja que salta del boton. */
  const texEquis = textura(96, 96, (ctx, w) => {
    ctx.fillStyle = '#ef4444'; ctx.beginPath(); ctx.arc(w / 2, w / 2, 44, 0, 7); ctx.fill();
    ctx.strokeStyle = '#fff'; ctx.lineWidth = 9; ctx.lineCap = 'round';
    ctx.beginPath(); ctx.moveTo(32, 32); ctx.lineTo(64, 64); ctx.moveTo(64, 32); ctx.lineTo(32, 64); ctx.stroke();
  }, 3);
  function crearEquis() {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(0.3, 0.3), new THREE.MeshBasicMaterial({ map: texEquis, transparent: true, depthWrite: false, clippingPlanes: [corteViejo] }));
    m.renderOrder = 800; pantalla.add(m); return m;
  }
  const equisLlamar = crearEquis();
  const equisComprar = crearEquis();

  /* El dedo: un punto que se posa, aprieta, y deja una onda. */
  const texDedo = textura(96, 96, (ctx, w) => {
    const g = ctx.createRadialGradient(w / 2, w / 2, 4, w / 2, w / 2, 44);
    g.addColorStop(0, 'rgba(255,255,255,.95)'); g.addColorStop(0.7, 'rgba(255,255,255,.55)'); g.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, w);
  }, 2);
  const texOnda = textura(128, 128, (ctx, w) => {
    ctx.strokeStyle = 'rgba(255,255,255,.95)'; ctx.lineWidth = 7; ctx.beginPath(); ctx.arc(w / 2, w / 2, 54, 0, 7); ctx.stroke();
  }, 2);
  const dedo = new THREE.Mesh(new THREE.PlaneGeometry(0.2, 0.2), new THREE.MeshBasicMaterial({ map: texDedo, transparent: true, depthWrite: false, opacity: 0 }));
  const onda = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: texOnda, transparent: true, depthWrite: false, opacity: 0 }));
  dedo.renderOrder = 850; onda.renderOrder = 849;
  pantalla.add(dedo, onda);

  /* El escaner: una linea de luz que baja por el telefono. */
  const escaner = new THREE.Group();
  telefono.add(escaner);
  const lineaEscaner = new THREE.Mesh(new THREE.PlaneGeometry(1.72, 0.022), new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 5.2, 8), transparent: true, depthWrite: false, toneMapped: false }));
  lineaEscaner.position.z = 0.12; lineaEscaner.renderOrder = 870;
  const texBarrido = textura(64, 128, (ctx, w, h) => {
    const g = ctx.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, 'rgba(120,190,255,0)'); g.addColorStop(1, 'rgba(120,190,255,.95)');
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  }, 1);
  const estela = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 0.5), new THREE.MeshBasicMaterial({ map: texBarrido, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.5 }));
  estela.position.set(0, 0.25, 0.115); estela.renderOrder = 860;
  escaner.add(lineaEscaner, estela);
  /* En vivo no hay pasada de resplandor: la linea lleva su propio halo. */
  let haloEscaner = null;
  if (op.vivo) {
    haloEscaner = new THREE.Mesh(new THREE.PlaneGeometry(2.5, 0.42), new THREE.MeshBasicMaterial({ map: texHalo, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, color: 0x7cc4ff, opacity: 0 }));
    haloEscaner.position.z = 0.125; haloEscaner.renderOrder = 869;
    escaner.add(haloEscaner);
  }

  /* El haz que une el logo con la linea. */
  const geoHaz = new THREE.BufferGeometry();
  geoHaz.setAttribute('position', new THREE.BufferAttribute(new Float32Array(9), 3));
  const haz = new THREE.Mesh(geoHaz, new THREE.MeshBasicMaterial({ color: 0x60a5fa, transparent: true, opacity: 0, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false }));
  haz.frustumCulled = false; haz.renderOrder = 840;
  escena.add(haz);

  /* ----- logo 3D: la silueta del logo, extruida, con el arte al frente ----- */
  const formaLogo = new THREE.Shape(silueta.puntos.map(([x, y]) => new THREE.Vector2(x * 0.95, y * 0.95)));
  const geoLogo = new THREE.ExtrudeGeometry(formaLogo, { depth: 0.09, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.018, bevelSegments: 4 });
  geoLogo.translate(0, 0, -0.045);
  const logo = new THREE.Group();
  const matLogo = new THREE.MeshPhysicalMaterial({ color: 0x0b2a6b, metalness: 0.9, roughness: 0.24, emissive: 0x1d4ed8, emissiveIntensity: 0.35, clearcoat: 0.6 });
  logo.add(new THREE.Mesh(geoLogo, matLogo));
  const proporcion = silueta.alto / silueta.ancho;
  const arteLogo = new THREE.Mesh(new THREE.PlaneGeometry(1, proporcion), new THREE.MeshBasicMaterial({ map: texLogo, transparent: true, depthWrite: false }));
  arteLogo.position.z = 0.068; arteLogo.renderOrder = 880;
  logo.add(arteLogo);
  const haloLogo = new THREE.Mesh(new THREE.PlaneGeometry(2.4, 2.4), new THREE.MeshBasicMaterial({ map: texHalo, transparent: true, opacity: 0.4, depthWrite: false, blending: THREE.AdditiveBlending, color: 0x3b82f6 }));
  haloLogo.position.z = -0.12;
  logo.add(haloLogo);
  escena.add(logo);

  /* ----- burbujas de mensajes ----- */
  const U = 0.0043;                 // unidades 3D por px de diseño de la burbuja
  const medidor = op.nuevoLienzo(8, 8).getContext('2d');
  const burbujas = MENSAJES.map((frase, i) => {
    medidor.font = `600 27px ${NUEVA}`;
    const anchoPx = Math.ceil(medidor.measureText(frase).width) + 58;
    const altoPx = 76;
    const w = anchoPx * U, h = altoPx * U, rad = h * 0.36;
    const forma = redondeada(w, h, rad);
    const geo = new THREE.ExtrudeGeometry(forma, { depth: 0.028, bevelEnabled: true, bevelThickness: 0.012, bevelSize: 0.012, bevelSegments: 3, curveSegments: 16 });
    geo.translate(0, 0, -0.014);
    const grupo = new THREE.Group();
    grupo.add(new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ color: 0xf4f7fb, roughness: 0.42, metalness: 0, emissive: 0x9aa7bf, emissiveIntensity: 0.16 })));
    /* la colita de la burbuja */
    const cola = new THREE.Shape();
    cola.moveTo(-w / 2 + rad * 0.5, -h / 2 + 0.01); cola.lineTo(-w / 2 - 0.035, -h / 2 - 0.085); cola.lineTo(-w / 2 + rad * 1.5, -h / 2 + 0.01);
    const geoCola = new THREE.ExtrudeGeometry(cola, { depth: 0.028, bevelEnabled: false });
    geoCola.translate(0, 0, -0.014);
    grupo.add(new THREE.Mesh(geoCola, grupo.children[0].material));
    const texFrase = textura(anchoPx, altoPx, (ctx, cw, ch) => {
      texto(ctx, frase, 26, ch / 2 + 1, `600 27px ${NUEVA}`, '#0b141a');
      ctx.fillStyle = '#22c55e'; ctx.beginPath(); ctx.arc(cw - 15, 17, 6.5, 0, 7); ctx.fill();
    }, 3);
    const frente = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: texFrase, transparent: true, depthWrite: false }));
    frente.position.z = 0.03; frente.renderOrder = 890;
    grupo.add(frente);
    grupo.visible = false;
    escena.add(grupo);
    return { grupo, puesto: PUESTOS[i], i };
  });

  /* ---------- un cuadro ---------- */
  const v = new THREE.Vector3();
  const v2 = new THREE.Vector3();
  const qA = new THREE.Quaternion();
  const qB = new THREE.Quaternion();
  const eu = new THREE.Euler();
  const ROJO = new THREE.Color(0xff3b30), AZUL = new THREE.Color(0x2563eb), VERDE = new THREE.Color(0x22c55e);
  const colorFase = new THREE.Color();

  function toque(p, inicio, pieza, dx = 0) {
    /* devuelve cuanto se hunde el boton (0..1) y coloca el dedo y la onda */
    const llega = tramo(p, inicio - 0.022, inicio - 0.006);
    const aprieta = tramo(p, inicio, inicio + 0.008);
    const suelta = tramo(p, inicio + 0.03, inicio + 0.046);
    const visible = llega * (1 - suelta);
    if (visible > 0.001) {
      const escala = mezcla(1.9, 1, frena(llega)) * mezcla(1, 0.78, aprieta);
      dedo.position.set(pieza.base.x + dx, pieza.base.y - 0.01, pieza.malla.position.z + 0.02);
      dedo.scale.setScalar(escala);
      dedo.material.opacity = Math.max(dedo.material.opacity, 0.9 * visible);
    }
    const o = tramo(p, inicio + 0.004, inicio + 0.05);
    if (o > 0 && o < 1) {
      onda.position.set(pieza.base.x + dx, pieza.base.y - 0.01, pieza.malla.position.z + 0.015);
      onda.scale.setScalar(mezcla(0.12, 0.62, frena(o)));
      onda.material.opacity = 0.85 * (1 - o);
    }
    return aprieta * (1 - tramo(p, inicio + 0.012, inicio + 0.03));
  }

  pintar = function (p) {
    p = limita(p);
    const T = TIEMPOS;

    /* camara y telefono */
    const cam = clave(CAMARA, p);
    const deriva = Math.sin(p * Math.PI * 2) * (MOVIL ? 0.35 : 0.6);
    camara.position.set(cam.tx + deriva, cam.ty + 0.25, cam.d);
    camara.lookAt(cam.tx, cam.ty, 0);
    const g = clave(GIRO, p);
    telefono.rotation.set(g.rx * GRADOS, (g.ry + Math.sin(p * 31) * 0.8) * GRADOS, g.rz * GRADOS);
    telefono.position.y = Math.sin(p * 17) * 0.03;
    telefono.updateMatrixWorld(true);

    /* escaner: la linea baja de 1.9 a -1.9 en el espacio del telefono */
    const e = tramo(p, T.escaner[0], T.escaner[1]);
    const yEscaner = mezcla(1.95, -1.95, e);
    corteViejoLocal.constant = yEscaner;
    corteNuevoLocal.constant = -yEscaner;
    corteViejo.copy(corteViejoLocal).applyMatrix4(telefono.matrixWorld);
    corteNuevo.copy(corteNuevoLocal).applyMatrix4(telefono.matrixWorld);
    const escaneando = suave(tramo(p, T.escaner[0] - 0.012, T.escaner[0] + 0.012)) * (1 - suave(tramo(p, T.escaner[1] - 0.012, T.escaner[1] + 0.012)));
    escaner.position.y = yEscaner;
    escaner.visible = escaneando > 0.001;
    lineaEscaner.material.opacity = escaneando;
    estela.material.opacity = 0.5 * escaneando;
    if (haloEscaner) haloEscaner.material.opacity = 0.85 * escaneando;
    v.set(0, yEscaner, 0.5); telefono.localToWorld(v);
    luzEscaner.position.copy(v);
    luzEscaner.intensity = 45 * escaneando;

    /* fase 1: errores y colapso */
    const al = Math.max(0.95 * pulso(p, T.errorLlamar + 0.008, 0.013), 0.95 * pulso(p, T.errorComprar + 0.008, 0.013), 0.8 * suave(tramo(p, T.colapso[0], T.colapso[0] + 0.06)))
      * (1 - suave(tramo(p, T.logoEntra[0] + 0.01, T.escaner[0] + 0.02)));
    alarma.intensity = 26 * al;
    tinteRojo.material.opacity = 0.17 * al;
    const colapso = suave(tramo(p, T.colapso[0], T.colapso[1]));

    dedo.material.opacity = 0; onda.material.opacity = 0;
    const hundeLlamar = toque(p, T.toqueLlamar, porId.vllamar, 0.1);
    const hundeComprar = toque(p, T.toqueComprar, porId.vcomprar, 0.1);
    const hundeWa = toque(p, T.toqueWa, porId.nwa, 0.02);

    for (const pz of viejas) {
      const [gz, dz, dx, dy] = pz.def.suelta;
      let x = pz.base.x + dx * colapso, y = pz.base.y + dy * colapso, z = 0.004 + dz * colapso;
      let escala = 1;
      if (pz.def.id === 'vllamar') {
        const fallo = p >= T.errorLlamar;
        pz.mat.map = fallo ? pz.texError : pz.texNormal;
        x += Math.sin((p - T.errorLlamar) * 1500) * 0.022 * tramo(p, T.errorLlamar, T.errorLlamar + 0.004) * (1 - tramo(p, T.errorLlamar + 0.004, T.errorLlamar + 0.04));
        escala = 1 - 0.05 * hundeLlamar;
      }
      if (pz.def.id === 'vcomprar') {
        const fallo = p >= T.errorComprar;
        pz.mat.map = fallo ? pz.texError : pz.texNormal;
        x += Math.sin((p - T.errorComprar) * 1500) * 0.022 * tramo(p, T.errorComprar, T.errorComprar + 0.004) * (1 - tramo(p, T.errorComprar + 0.004, T.errorComprar + 0.04));
        escala = 1 - 0.05 * hundeComprar;
      }
      pz.malla.position.set(x, y, z);
      pz.malla.rotation.set(-0.12 * colapso * Math.sign(gz), 0.1 * colapso * Math.sign(-gz), gz * GRADOS * colapso);
      pz.malla.scale.setScalar(escala);
      pz.malla.renderOrder = 100 + Math.round(z * 1000);
      pz.sombra.position.set(pz.base.x + 0.06 * colapso, pz.base.y - 0.09 * colapso, 0.002);
      pz.sombra.material.opacity = 0.55 * colapso;
      pz.sombra.renderOrder = 20;
    }
    for (const [equis, pz, t0] of [[equisLlamar, porId.vllamar, T.errorLlamar], [equisComprar, porId.vcomprar, T.errorComprar]]) {
      const sale = frena(tramo(p, t0, t0 + 0.022));
      equis.visible = sale > 0;
      equis.scale.setScalar(mezcla(0.2, 1, sale) * (1 + 0.12 * pulso(p, t0 + 0.02, 0.012)));
      equis.position.set(pz.malla.position.x + 0.56, pz.malla.position.y + 0.12, pz.malla.position.z + 0.06 + 0.16 * sale);
    }

    /* fase 2: cada pieza nueva aterriza cuando la linea ya paso por ella */
    for (const pz of nuevas) {
      const pasado = (pz.base.y - yEscaner) / 0.62;
      const posa = frena(limita(pasado + 0.25));
      const alto = 0.34 * (1 - posa);
      let z = 0.005 + pz.def.z * 0.004 + alto;
      let escala = mezcla(1.07, 1, posa);
      let y = pz.base.y;
      if (pz.def.id === 'nwa') {
        const late = suave(tramo(p, T.logoSella[0], T.logoSella[0] + 0.02)) * (1 - tramo(p, T.toqueWa, T.toqueWa + 0.005));
        escala *= 1 + 0.06 * late * (0.5 + 0.5 * Math.sin(p * 520));
        escala *= 1 - 0.07 * hundeWa;
        z += 0.012 * late;
      }
      pz.malla.position.set(pz.base.x, y, z);
      pz.malla.scale.setScalar(escala);
      pz.malla.renderOrder = 100 + Math.round(z * 1000);
      pz.sombra.position.set(pz.base.x + 0.05 * (1 - posa), pz.base.y - 0.08 * (1 - posa), 0.0025);
      pz.sombra.material.opacity = 0.5 * (1 - posa) + 0.12;
      pz.sombra.renderOrder = 21;
    }

    /* logo: lejos al principio, viene a arreglar, y queda de sello en el telefono */
    const entra = frena(tramo(p, T.logoEntra[0], T.logoEntra[1]));
    const sella = suave(tramo(p, T.logoSella[0], T.logoSella[1]));
    const esconde = suave(tramo(p, 0.05, 0.13));
    v.copy(LOGO.cresta).lerp(LOGO.oculto, esconde).lerp(LOGO.puesto, entra);
    v.y += Math.sin(p * 23) * 0.04 * (1 - sella) * entra;
    v2.copy(LOGO.sello); telefono.localToWorld(v2);
    logo.position.copy(v).lerp(v2, sella);
    const escalaLogo = mezcla(mezcla(mezcla(LOGO.escalaCresta, LOGO.escalaOculto, esconde), 1, entra), LOGO.escalaSello, sella) * LOGO.ancho;
    logo.scale.setScalar(escalaLogo);
    eu.set(mezcla(-4, MOVIL ? 20 : 6, entra) * GRADOS, mezcla(MOVIL ? -16 : 22, MOVIL ? 0 : -24, entra) * GRADOS + Math.sin(p * 13) * 0.06, mezcla(-6, 0, entra) * GRADOS);
    qA.setFromEuler(eu);
    eu.set(0, 0, -12 * GRADOS); qB.setFromEuler(eu).premultiply(telefono.quaternion);
    logo.quaternion.copy(qA).slerp(qB, sella);
    const trabajando = escaneando;
    const despierto = suave(tramo(p, T.logoEntra[0] - 0.02, T.logoEntra[0] + 0.05));
    matLogo.emissiveIntensity = mezcla(0.08, 0.3, despierto) + 0.9 * trabajando;
    arteLogo.material.color.setScalar(mezcla(0.42, 1, despierto));
    haloLogo.material.opacity = mezcla(0.1, 0.4, despierto) + 0.35 * trabajando;
    /* el haz: del logo a la linea del escaner */
    const posHaz = geoHaz.attributes.position;
    v.set(0, -0.2 * escalaLogo, 0.05); logo.localToWorld(v); posHaz.setXYZ(0, v.x, v.y, v.z);
    v.set(-0.78, yEscaner, 0.1); telefono.localToWorld(v); posHaz.setXYZ(1, v.x, v.y, v.z);
    v.set(0.78, yEscaner, 0.1); telefono.localToWorld(v); posHaz.setXYZ(2, v.x, v.y, v.z);
    posHaz.needsUpdate = true;
    haz.material.opacity = 0.16 * escaneando;

    /* fase 3: burbujas */
    const fin = suave(tramo(p, T.final[0], T.final[1]));
    v2.copy(porId.nwa.base); v2.z = 0.12; pantalla.localToWorld(v2);
    let cuantas = 0;
    for (const b of burbujas) {
      const t0 = T.burbujas + b.i * T.pasoBurbuja;
      const t = tramo(p, t0, t0 + T.durBurbuja);
      b.grupo.visible = t > 0;
      if (t <= 0) continue;
      cuantas += Math.min(1, t * 2);
      const a = frena(t);
      const [px, py, pz, gr] = b.puesto;
      const junta = mezcla(1, MOVIL ? 0.82 : 0.66, fin);
      v.set(px * junta, py + Math.sin(p * 46 + b.i * 1.7) * 0.035, pz);
      b.grupo.position.copy(v2).lerp(v, a);
      b.grupo.position.z += Math.sin(Math.PI * a) * 0.7;
      b.grupo.scale.setScalar(mezcla(0.1, 1, frena(Math.min(1, t * 1.5))));
      b.grupo.rotation.set(mezcla(g.rx, -3, a) * GRADOS, mezcla(g.ry, gr, a) * GRADOS, mezcla(0, gr * 0.35, a) * GRADOS);
    }
    luzVerde.intensity = 0.55 * cuantas;

    /* ambiente por fase */
    const hacia2 = suave(tramo(p, T.logoEntra[0], T.escaner[0]));
    const hacia3 = suave(tramo(p, T.logoSella[1], T.burbujas + 0.08));
    colorFase.copy(AZUL).lerp(ROJO, al * 0.5).lerp(VERDE, hacia3 * 0.32);
    haloPiso.material.color.copy(colorFase);
    haloPiso.material.opacity = 0.42 + 0.2 * hacia2;
    haloFondo.material.color.copy(colorFase);
    haloFondo.material.opacity = 0.2 + 0.1 * hacia2 - 0.06 * fin;
    haloFondo.position.set(0, 0.2, -2.2);
    contra.intensity = 70 + 40 * hacia3;
    datos.escaneando = escaneando;

    for (let i = 0; i < N_POLVO; i++) {
      posPolvo[i * 3] = basePolvo[i * 3] + Math.sin(p * 6 + i) * 0.25;
      posPolvo[i * 3 + 1] = basePolvo[i * 3 + 1] + p * 1.4 + Math.sin(p * 9 + i * 0.7) * 0.15;
      posPolvo[i * 3 + 2] = basePolvo[i * 3 + 2];
    }
    geoPolvo.attributes.position.needsUpdate = true;

    if (op.alRenderizar) op.alRenderizar(datos); else renderer.render(escena, camara);
  };
}

await armar();
return {
  pintar,
  renderer, escena, camara, forma: FORMA,
  redimensionar(ancho, alto) {
    renderer.setSize(ancho, alto, false);
    camara.aspect = ancho / alto;
    camara.updateProjectionMatrix();
  },
  liberar() { renderer.dispose(); },
};
}
