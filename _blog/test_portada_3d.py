#!/usr/bin/env python3
"""Pruebas de la portada 3D y de /servicios/webs-con-animacion-3d/ (solo biblioteca estandar).

POR QUE EXISTE
  La portada pasa de un hero fijo a una historia que avanza con el scroll: 121
  cuadros por forma, GSAP y sonido. Es facil que algo de eso se rompa sin que
  se note mirando la pagina (un cuadro que falta, un numero inventado en una
  tarjeta, la animacion metida a la fuerza a quien pidio menos movimiento).

QUE REVISA
  - Los cuadros: estan todos los que dice data-cuadros, en las dos formas, y
    ninguno pasa de 60 KB ni el total de una forma de 3 MB.
  - Lo primero que se ve: el <img> de la portada existe, pesa menos de 60 KB y
    va precargado; el H1 sigue siendo el de siempre.
  - Rendimiento: GSAP no esta en un <script src> del HTML (se baja despues del
    load y se ejecuta con el primer gesto) y la portada no usa <video>.
  - La escena en vivo: estan el worker, su letra y su logo; el worker no va en
    el HTML; y hay respaldo con cuadros si no hay tarjeta de video o si falla.
  - Menos movimiento: el <head> la revisa ANTES de activar la version animada,
    y el CSS de la version animada cuelga entero de html.historia-viva.
  - Los casos: las cuatro tarjetas enlazan a algo que existe y no traen mas
    cifras que la de growth/casos.py del CRM ("mas de 2.000 productos").
  - Texto: ni rayas largas ni comillas angulares en lo que se agrego.
  - El servicio: title, canonical y og:url propios (no los del armazon), el
    precio en UF igual en la tabla, el FAQ y el indice de servicios.

Uso:  python -B _blog/test_portada_3d.py [--raiz RUTA] [-v]
"""
import html
import json
import os
import re
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
if "--raiz" in sys.argv:
    i = sys.argv.index("--raiz")
    RAIZ = os.path.abspath(sys.argv[i + 1])
    del sys.argv[i:i + 2]


def leer(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as f:
        return f.read()


def texto_visible(trozo):
    sin = re.sub(r"<(script|style)\b.*?</\1>", " ", trozo, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", sin))).strip()


@unittest.skip("09-12-2026: la historia 3D salio de la portada (portada clara, b3fbf6a). "
               "Si vuelve a la home, quitar este skip: las pruebas siguen siendo las correctas.")
class Portada(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = leer("index.html")
        m = re.search(r'<section class="historia".*?</section>', cls.home, re.S)
        assert m, "la portada no tiene la seccion de la historia"
        cls.seccion = m.group(0)
        cls.js = leer("assets", "js", "portada-3d.js")
        cls.css = leer("assets", "css", "style.css")

    def test_estan_todos_los_cuadros_y_son_livianos(self):
        n = int(re.search(r'data-cuadros="(\d+)"', self.seccion).group(1))
        self.assertGreaterEqual(n, 60)
        for forma in ("m", "e"):
            carpeta = os.path.join(RAIZ, "assets", "img", "portada-3d", forma)
            total = 0
            for i in range(n):
                ruta = os.path.join(carpeta, "%03d.webp" % i)
                self.assertTrue(os.path.isfile(ruta), "falta el cuadro %s/%03d.webp" % (forma, i))
                peso = os.path.getsize(ruta)
                self.assertLess(peso, 60 * 1024, "%s/%03d.webp pesa %d KB" % (forma, i, peso // 1024))
                total += peso
            self.assertEqual(len([a for a in os.listdir(carpeta) if a.endswith(".webp")]), n,
                             "hay cuadros de mas en %s/ (quedaron de un render anterior)" % forma)
            self.assertLess(total, 3 * 1024 * 1024, "la forma %s pesa %.1f MB" % (forma, total / 1024 / 1024))

    def test_la_portada_se_ve_antes_de_la_animacion(self):
        for forma in ("m", "e"):
            ruta = "/assets/img/portada-3d/%s-portada.webp" % forma
            self.assertIn(ruta, self.seccion)
            self.assertRegex(self.home, r'<link rel="preload" as="image" href="%s"' % re.escape(ruta))
            self.assertLess(os.path.getsize(os.path.join(RAIZ, ruta.lstrip("/"))), 60 * 1024)
        self.assertRegex(self.seccion, r'<img src="/assets/img/portada-3d/m-portada\.webp"[^>]*fetchpriority="high"')
        self.assertEqual(len(re.findall(r"<h1\b", self.home)), 1)
        h1 = texto_visible(re.search(r"<h1\b.*?</h1>", self.home, re.S).group(0))
        h1 = re.sub(r"\s+([,.:;])", r"\1", h1)      # al sacar las etiquetas queda un espacio antes de la coma
        self.assertTrue(h1.startswith("Sitios que venden, no solo que se ven bien"), h1)
        self.assertIn("Diseño y desarrollo de páginas web en Chile", h1)

    def test_gsap_no_compite_con_la_carga(self):
        self.assertNotRegex(self.home, r'<script[^>]+src="[^"]*(gsap|ScrollTrigger)', "GSAP no va en un <script src>: se baja despues del load")
        self.assertRegex(self.home, r'<script src="/assets/js/portada-3d\.js\?v=[^"]+" defer></script>')
        for nombre in ("gsap.min.js", "ScrollTrigger.min.js"):
            self.assertTrue(os.path.isfile(os.path.join(RAIZ, "assets", "js", "vendor", nombre)))
        self.assertTrue("window.addEventListener('load'" in self.js, "el arranque espera al evento load")
        self.assertFalse("<video" in self.seccion, "la portada no lleva <video>")
        self.assertFalse("createElement('video')" in self.js, "los cuadros van en canvas, no en un video")

    def test_menos_movimiento_se_respeta(self):
        temprano = re.search(r"<!-- historia-temprano.*?</script>", self.home, re.S).group(0)
        self.assertIn("prefers-reduced-motion: reduce", temprano)
        self.assertIn("saveData", temprano)
        self.assertLess(self.home.index("historia-temprano"), self.home.index("<body"), "la decision va en el <head>, antes del primer cuadro")
        # sin la clase del <head>, el JS no arma nada animado
        self.assertTrue("if (!html.classList.contains('historia-viva')) {" in self.js, "sin la clase del head no se anima nada")
        # todo lo que pega el escenario y alarga la seccion cuelga de html.historia-viva
        for regla in re.findall(r"([^{}]*)\{[^{}]*position:\s*sticky[^{}]*\}", self.css):
            if "historia" in regla:
                self.assertIn("html.historia-viva", regla)
        self.assertRegex(self.css, r"html\.historia-viva \.historia \{[^}]*height:")
        # cada fase tiene su imagen fija para la version quieta
        self.assertEqual(len(re.findall(r'<picture class="historia__fija">', self.seccion)), 3)

    def test_los_casos_son_reales_y_sin_cifras_inventadas(self):
        tarjetas = re.findall(r'<a class="caso3d" href="([^"]+)"[^>]*>(.*?)</a>', self.seccion, re.S)
        self.assertEqual(len(tarjetas), 4)
        nombres = []
        for href, cuerpo in tarjetas:
            nombres.append(texto_visible(re.search(r'<strong class="caso3d__nombre">(.*?)</strong>', cuerpo, re.S).group(1)))
            if href.startswith("/"):
                self.assertTrue(os.path.isfile(os.path.join(RAIZ, href.strip("/"), "index.html")), href)
            else:
                self.assertTrue(href.startswith("https://"), href)
                self.assertNotIn("onrender.com", href)
            texto = texto_visible(cuerpo)
            sin_nombre = texto.replace(nombres[-1], "")
            self.assertEqual(re.findall(r"\d[\d.,]*", sin_nombre.replace("2.000", "")), [],
                             "cifra que no viene de growth/casos.py: %r" % texto)
        self.assertEqual(nombres, ["Medina4x4", "Punto Parcelas", "Sindicato AZA", "Vizo Glow"])
        self.assertIn("más de 2.000 productos, carrito y pago con tarjeta", texto_visible(self.seccion))

    def test_texto_sin_rayas_ni_comillas_angulares(self):
        servicio = leer("servicios", "webs-con-animacion-3d", "index.html")
        principal = re.search(r"<main\b.*?</main>", servicio, re.S).group(0)
        for nombre, trozo in (("portada", self.seccion), ("servicio", principal)):
            visible = texto_visible(trozo)
            for signo in ("—", "–", "«", "»"):
                self.assertNotIn(signo, visible, "%s: aparece %r" % (nombre, signo))

    def test_la_escena_en_vivo_tiene_todo_y_no_frena_la_pagina(self):
        # el worker, la letra y el logo que le pide existen, y el worker va fuera del HTML
        for partes in (("assets", "js", "portada-3d-vivo.js"), ("assets", "fonts", "montserrat-latin.woff2"), ("assets", "img", "portada-3d", "logo-3d.webp")):
            self.assertTrue(os.path.isfile(os.path.join(RAIZ, *partes)), "/".join(partes))
        self.assertFalse("portada-3d-vivo.js" in self.home, "el worker lo parte portada-3d.js despues del load, no el HTML")
        self.assertTrue("new Worker('/assets/js/portada-3d-vivo.js" in self.js)
        self.assertLess(os.path.getsize(os.path.join(RAIZ, "assets", "js", "portada-3d-vivo.js")), 700 * 1024)
        # sin tarjeta de video utilizable o si el worker falla, se sigue con los cuadros
        self.assertTrue("failIfMajorPerformanceCaveat" in self.js, "no se dibuja WebGL por software: seria peor que los cuadros")
        self.assertTrue("function aCuadros()" in self.js, "falta el camino de vuelta a los cuadros")
        self.assertRegex(self.js[self.js.index("obrero.onerror"):][:200], r"aCuadros\(\)", "si el worker no carga hay que volver a los cuadros")
        # la medicion en el equipo real no corre en el sitio publicado: solo con ?diag o en el puerto del servidor local
        self.assertTrue("var DIAG = /[?&]diag\\b/.test(window.location.search) || window.location.port === '8765';" in self.js)
        # la fuente del worker es la escena de docs/, que no se despliega pero tiene que estar en el repo
        for nombre in ("nucleo.js", "vivo.js", "escena.js", "package.json"):
            self.assertTrue(os.path.isfile(os.path.join(RAIZ, "docs", "portada-3d", nombre)), nombre)

    def test_un_robot_de_buscador_no_paga_la_historia(self):
        # Un robot dibuja sin tarjeta de video (cae al respaldo con cuadros) y no hace gestos. Medido el 30-11-2026:
        # pedia los 121 cuadros (2,4 MB por visita) y, con la pantalla de 12.140 px con que Google captura, la
        # seccion media 63.000 px. El resto de los cuadros se pide solo con un gesto, y el alto tiene tope en px.
        llamadas = [l.strip() for l in self.js.splitlines() if "pedirResto()" in l and "function pedirResto" not in l]
        sueltas = [l for l in llamadas if not l.startswith("if (activado)")]
        self.assertEqual(len(sueltas), 1, "pedirResto() sin gesto: %r" % sueltas)
        self.assertIn(sueltas[0], self.js[self.js.index("function activar()"):][:700], "el resto de los cuadros solo se pide con un gesto")
        self.assertRegex(self.css, r"--historia-viaje: min\(420svh, \d+px\)", "el recorrido necesita un tope en px")
        self.assertRegex(self.css, r"--historia-alto-vivo: min\(calc\(100svh - var\(--header-h\)\), \d+px\)", "el escenario necesita un tope en px")

    def test_el_sonido_no_se_descarga_solo(self):
        self.assertNotRegex(self.home, r"\.mp3")
        self.assertNotIn("<audio", self.home)
        for nombre in re.findall(r"\['toque'[^\]]*\]", self.js)[0].strip("[]").replace("'", "").split(", "):
            self.assertTrue(os.path.isfile(os.path.join(RAIZ, "assets", "audio", "portada-3d", nombre + ".mp3")), nombre)


class Servicio(unittest.TestCase):
    URL = "https://www.gogodevs.cl/servicios/webs-con-animacion-3d/"

    @classmethod
    def setUpClass(cls):
        cls.t = leer("servicios", "webs-con-animacion-3d", "index.html")

    def test_lo_que_es_por_pagina_es_de_esta_pagina(self):
        self.assertIn('<link rel="canonical" href="%s">' % self.URL, self.t)
        self.assertIn('<meta property="og:url" content="%s">' % self.URL, self.t)
        titulo = re.search(r"<title>(.*?)</title>", self.t).group(1)
        self.assertIn("animación 3D", titulo)
        self.assertLessEqual(len(titulo), 65)
        cabeza = self.t[:self.t.index("<body")]
        self.assertNotIn("mantencion-web", cabeza)
        self.assertNotIn("Mantención", cabeza)
        desc = re.search(r'<meta name="description" content="([^"]*)">', self.t).group(1)
        self.assertLessEqual(len(desc), 160)
        self.assertIn('<meta property="og:description" content="%s">' % desc, self.t)
        self.assertIn('<meta name="twitter:description" content="%s">' % desc, self.t)
        self.assertEqual(len(re.findall(r"<h1\b", self.t)), 1)

    def test_el_precio_es_el_mismo_en_todas_partes(self):
        principal = re.search(r"<main\b.*?</main>", self.t, re.S).group(0)
        montos = set(re.findall(r"(\d+(?:,\d+)?) UF", texto_visible(principal)))
        self.assertEqual(montos, {"6", "15", "20"}, "montos en UF publicados: %s" % sorted(montos))
        indice = leer("servicios", "index.html")
        tarjeta = re.search(r"<h3>Webs con animación 3D</h3>(.*?)</article>", indice, re.S).group(1)
        self.assertIn("Desde 6 UF", tarjeta)
        self.assertIn('href="/servicios/webs-con-animacion-3d/"', tarjeta)
        self.assertIn("<loc>%s</loc>" % self.URL, leer("sitemap.xml"))

    def test_el_faq_declarado_es_el_que_se_ve(self):
        visibles = [texto_visible(p) for p in re.findall(r"<summary>(.*?)</summary>", self.t, re.S)]
        declaradas = []
        for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.t, re.S):
            datos = json.loads(bloque)
            if isinstance(datos, dict) and datos.get("@type") == "FAQPage":
                declaradas = [q["name"] for q in datos["mainEntity"]]
        self.assertTrue(declaradas)
        self.assertEqual(declaradas, visibles)

    def test_no_promete_lo_que_no_se_ofrece(self):
        visible = texto_visible(re.search(r"<main\b.*?</main>", self.t, re.S).group(0)).lower()
        for frase in ("hosting incluido", "dominio incluido", "primer año", "cuotas", "garantizado", "wix"):
            self.assertNotIn(frase, visible)


if __name__ == "__main__":
    unittest.main()
