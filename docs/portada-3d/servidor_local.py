"""Servidor local para revisar el sitio en el PC y en el celular (misma red wifi).

    python docs/portada-3d/servidor_local.py                    # puerto 8765, este repo
    python docs/portada-3d/servidor_local.py 8770
    python docs/portada-3d/servidor_local.py 8766 ../otro-worktree   # otra carpeta (para comparar antes y despues)

Por que no `python -m http.server`: ese no comprime, y el hosting real si. Sin
gzip el JS y el CSS pesan el triple en la medicion y Lighthouse castiga algo
que en produccion no pasa. Este comprime texto y, como el hosting, NO manda
Cache-Control.

No se despliega: `docs/` esta excluido del mirror.
"""
import gzip
import json
import os
import sys
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
COMPRIMIBLES = ('.html', '.css', '.js', '.json', '.svg', '.xml', '.txt')


class Manejador(SimpleHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def __init__(self, *a, **k):
        super().__init__(*a, directory=RAIZ, **k)

    def log_message(self, *a):
        pass

    def do_GET(self):
        ruta = self.translate_path(self.path)
        if os.path.isdir(ruta):
            if not self.path.split('?')[0].endswith('/'):
                self.send_response(301)
                self.send_header('Location', self.path.split('?')[0] + '/')
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            ruta = os.path.join(ruta, 'index.html')
        if not os.path.isfile(ruta):
            cuerpo = b'No encontrado'
            self.send_response(404)
            self.send_header('Content-Type', 'text/plain; charset=utf-8')
            self.send_header('Content-Length', str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        with open(ruta, 'rb') as f:
            datos = f.read()
        tipo = self.guess_type(ruta)
        if ruta.endswith(('.html', '.css', '.js', '.svg', '.xml', '.txt', '.json')) and 'charset' not in tipo:
            tipo += '; charset=utf-8'
        self.send_response(200)
        self.send_header('Content-Type', tipo)
        if ruta.endswith(COMPRIMIBLES) and 'gzip' in self.headers.get('Accept-Encoding', ''):
            datos = gzip.compress(datos, 6)
            self.send_header('Content-Encoding', 'gzip')
        self.send_header('Content-Length', str(len(datos)))
        self.end_headers()
        self.wfile.write(datos)

    do_HEAD = do_GET

    def do_POST(self):
        """/__diag: lo que la portada mide en el equipo que la esta mirando (ver assets/js/portada-3d.js).
        Queda en docs/portada-3d/salida/diag.jsonl, una linea por segundo y por equipo."""
        largo = min(int(self.headers.get('Content-Length') or 0), 20000)
        cuerpo = self.rfile.read(largo) if largo else b''
        if self.path.split('?')[0] == '/__diag' and cuerpo:
            destino = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'salida')
            os.makedirs(destino, exist_ok=True)
            try:
                dato = json.loads(cuerpo.decode('utf-8', 'replace'))
                dato['hora'] = time.strftime('%H:%M:%S')
                dato['desde'] = self.client_address[0]
                with open(os.path.join(destino, 'diag.jsonl'), 'a', encoding='utf-8') as f:
                    f.write(json.dumps(dato, ensure_ascii=False) + '\n')
            except ValueError:
                pass
        self.send_response(204)
        self.send_header('Content-Length', '0')
        self.end_headers()


if __name__ == '__main__':
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    if len(sys.argv) > 2:
        RAIZ = os.path.abspath(sys.argv[2])
    print(f'Sirviendo {RAIZ} en http://0.0.0.0:{puerto}/', flush=True)
    ThreadingHTTPServer(('0.0.0.0', puerto), Manejador).serve_forever()
