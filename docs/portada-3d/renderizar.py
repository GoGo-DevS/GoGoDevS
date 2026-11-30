"""Saca los cuadros de la portada 3D desde escena.html y los deja como webp.

Antes, una sola vez:   cd docs/portada-3d && npm install
Y el servidor local:   python docs/portada-3d/servidor_local.py 8765

    python docs/portada-3d/renderizar.py hoja              # hoja de contacto para revisar (no toca assets/)
    python docs/portada-3d/renderizar.py cuadros           # los cuadros de las dos formas a assets/img/portada-3d/
    python docs/portada-3d/renderizar.py cuadros movil     # solo una forma

Cada cuadro se dibuja al doble y se achica con Lanczos: bordes y letras limpios.
La cantidad de cuadros y la calidad estan en FORMAS; assets/js/portada-3d.js lee
el total desde el atributo data-cuadros del HTML, asi que si cambia aca cambia alla.

Necesita GPU: Chromium se lanza con ANGLE/D3D11. Sin eso cae a SwiftShader y demora mucho.
"""
import base64
import io
import json
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
BASE = 'http://127.0.0.1:8765/docs/portada-3d/escena.html'
DESTINO = RAIZ / 'assets' / 'img' / 'portada-3d'
SALIDA = AQUI / 'salida'

FORMAS = {
    'movil': {'tam': (720, 1280), 'cuadros': 121, 'calidad': 62, 'carpeta': 'm'},
    'escritorio': {'tam': (1440, 810), 'cuadros': 121, 'calidad': 60, 'carpeta': 'e'},
}
# Cuadros que tambien se guardan como imagen fija: el primero (lo que se ve al cargar,
# con mas calidad porque es el LCP) y uno por fase, para quien pide menos movimiento.
FIJOS = {'portada': 0.0, 'fase-1': 0.305, 'fase-2': 0.56, 'fase-3': 0.88}


def abrir(p, forma, ss=2):
    nav = p.chromium.launch(headless=True, args=['--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist'])
    pag = nav.new_page(viewport={'width': 900, 'height': 900})
    errores = []
    pag.on('console', lambda m: errores.append(m.text) if m.type == 'error' else None)
    pag.on('pageerror', lambda e: errores.append(str(e)))
    pag.goto(f'{BASE}?forma={forma}&ss={ss}', wait_until='load')
    try:
        pag.wait_for_function('window.pintar && window.listo', timeout=60000)
        pag.evaluate('window.listo')
    except Exception:
        print('ERRORES DE LA ESCENA:', errores)
        raise
    if errores:
        print('avisos de consola:', errores[:5])
    return nav, pag


def cuadro(pag, avance, tam):
    datos = pag.evaluate('p => { window.pintar(p); return document.getElementById("lienzo").toDataURL("image/png"); }', avance)
    im = Image.open(io.BytesIO(base64.b64decode(datos.split(',', 1)[1]))).convert('RGB')
    return im.resize(tam, Image.LANCZOS) if im.size != tam else im


def hoja(formas, avances=None):
    SALIDA.mkdir(exist_ok=True)
    avances = avances or [0, 0.06, 0.13, 0.16, 0.19, 0.25, 0.31, 0.36, 0.41, 0.47, 0.53, 0.60, 0.66, 0.70, 0.76, 0.84, 0.92, 1.0]
    with sync_playwright() as p:
        for forma in formas:
            w, h = FORMAS[forma]['tam']
            nav, pag = abrir(p, forma, ss=1)
            cols = 6 if forma == 'movil' else 3
            esc = 0.5 if forma == 'movil' else 0.42
            cw, ch = int(w * esc), int(h * esc)
            filas = -(-len(avances) // cols)
            lamina = Image.new('RGB', (cols * cw, filas * ch), (10, 20, 40))
            for i, a in enumerate(avances):
                im = cuadro(pag, a, (w, h))
                im.save(SALIDA / f'{forma}-{a:.3f}.png')
                lamina.paste(im.resize((cw, ch), Image.LANCZOS), ((i % cols) * cw, (i // cols) * ch))
            lamina.save(SALIDA / f'hoja-{forma}.jpg', quality=88)
            nav.close()
            print('hoja', forma, lamina.size)


def cuadros(formas):
    resumen = {}
    with sync_playwright() as p:
        for forma in formas:
            cfg = FORMAS[forma]
            carpeta = DESTINO / cfg['carpeta']
            carpeta.mkdir(parents=True, exist_ok=True)
            for viejo in carpeta.glob('*.webp'):
                viejo.unlink()
            nav, pag = abrir(p, forma, ss=2)
            n = cfg['cuadros']
            total = 0
            for i in range(n):
                im = cuadro(pag, i / (n - 1), cfg['tam'])
                destino = carpeta / f'{i:03d}.webp'
                im.save(destino, 'WEBP', quality=cfg['calidad'], method=6)
                total += destino.stat().st_size
            for nombre, a in FIJOS.items():
                im = cuadro(pag, a, cfg['tam'])
                im.save(DESTINO / f'{cfg["carpeta"]}-{nombre}.webp', 'WEBP', quality=80, method=6)
            nav.close()
            resumen[forma] = {'cuadros': n, 'kb_total': round(total / 1024), 'kb_promedio': round(total / 1024 / n, 1),
                              'portada_kb': round((DESTINO / f'{cfg["carpeta"]}-portada.webp').stat().st_size / 1024, 1)}
            print(forma, resumen[forma])
    # El resumen queda junto a la herramienta, no en assets/: no hace falta publicarlo.
    anterior = AQUI / 'resumen.json'
    previo = json.loads(anterior.read_text(encoding='utf-8')) if anterior.exists() else {}
    previo.update(resumen)
    anterior.write_text(json.dumps(previo, indent=1), encoding='utf-8')


if __name__ == '__main__':
    modo = sys.argv[1] if len(sys.argv) > 1 else 'hoja'
    formas = sys.argv[2:3] or list(FORMAS)
    if modo == 'hoja':
        avances = [float(x) for x in sys.argv[3:]] or None
        hoja(formas, avances)
    elif modo == 'cuadros':
        cuadros(formas)
    else:
        sys.exit('modo: hoja | cuadros')
