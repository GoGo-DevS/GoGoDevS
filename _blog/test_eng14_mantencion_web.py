#!/usr/bin/env python3
"""Pruebas de ENG-14 (y lo que toca de ENG-01) sobre la mantencion web (solo biblioteca estandar).

POR QUE EXISTE
  Search Console (25-10 al 21-11) mostro 175 impresiones de "mantencion web" y
  sus variantes cayendo en el ARTICULO y 1 en la pagina de servicio, con 0
  clics. El articulo llevaba "Mantencion web" al inicio del title desde el
  02-11 y el servicio no lo tenia ni en el title ni en el H1. ENG-14 pide que
  el servicio se quede con la palabra y que el articulo vuelva a su pregunta.

QUE REVISA
  - /servicios/mantencion-web/: title y H1 con "Mantención web"; description
    igual en meta, og y twitter; un enlace en el contenido al articulo con el
    texto "qué incluye la mantención"; FAQPage del JSON-LD igual al FAQ
    visible; ningun monto en UF fuera de la tabla publicada.
  - Articulo: el title vuelve a "¿Qué incluye la mantención de una página
    web?" (sin "mantención web"), el H1 sigue siendo esa pregunta, y el cuerpo
    enlaza al servicio con el texto "mantención web".
  - Una URL por intencion: solo el servicio lleva "mantención web" en el title.
  - Las frases prohibidas de ENG-01 ("hosting incluido", "primer año", etc.)
    no aparecen ni en el servicio ni en el articulo (fuente y HTML).

Uso:  python -B _blog/test_eng14_mantencion_web.py [--raiz RUTA] [-v]
"""
import html
import json
import os
import re
import sys
import unicodedata
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import publicar  # noqa: E402  (solo leer_borrador)

RAIZ = os.path.dirname(AQUI)
if "--raiz" in sys.argv:
    i = sys.argv.index("--raiz")
    RAIZ = os.path.abspath(sys.argv[i + 1])
    del sys.argv[i:i + 2]

SERVICIO = "servicios/mantencion-web/index.html"
SERVICIO_HREF = "/servicios/mantencion-web/"
ART_SLUG = "que-incluye-la-mantencion-de-una-pagina-web"
ART_HREF = "/blog/%s/" % ART_SLUG
ART_FUENTE = "_blog/programados/2026-10-16-que-incluye-la-mantencion-de-una-pagina-web.html"
ART_TITLE = "¿Qué incluye la mantención de una página web? | GoGoDevS"
PREGUNTA = "Qué incluye la mantención de una página web"
EXCLUIR = {".git", ".github", "_blog", "_programados", "_tree", "docs", "node_modules", ".vscode"}
# ENG-01, criterio 1 (docs/seo/ENGINEERING_BACKLOG.md)
PROHIBIDAS = ("hosting pagado", "No tienes que pagar ni renovar el hosting", "hosting incluido",
              "dominio incluido", "primer año", "a partir del segundo año", "hosting gratis",
              "sin costo de servidor")


def leer(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
        return fh.read()


def norm(texto):
    texto = html.unescape(re.sub(r"<[^>]+>", " ", texto))
    texto = re.sub(r"\s+", " ", texto).strip()
    return re.sub(r" ([.,;:?!])", r"\1", texto)  # "<a>x</a>." no deja un espacio antes del punto


def sin_tildes(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def title(t):
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    return html.unescape(m.group(1).strip()) if m else ""


def h1s(t):
    return [norm(h) for h in re.findall(r"<h1[^>]*>(.*?)</h1>", t, re.S)]


def meta(t, nombre):
    m = re.search(r'<meta (?:name|property)="%s" content="([^"]*)"' % re.escape(nombre), t)
    return html.unescape(m.group(1)) if m else None


def faq_jsonld(t):
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        o = json.loads(b)
        for n in [o] + o.get("@graph", []):
            if n.get("@type") == "FAQPage":
                return [(norm(q["name"]), norm(q["acceptedAnswer"]["text"])) for q in n["mainEntity"]]
    return []


def faq_visible(t):
    return [(norm(q), norm(a)) for q, a in
            re.findall(r'<details class="faq-item">\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>', t, re.S)]


def contenido(t):
    """El <main>: deja fuera el menu y el footer comun, que enlazan a todo."""
    i = t.find("<main")
    return t[i:t.find("</main>", i)] if i >= 0 else ""


def anclas(t, href):
    return [norm(a) for a in re.findall(r'<a [^>]*href="%s"[^>]*>(.*?)</a>' % re.escape(href), t, re.S)]


def titulos_publicables():
    for dirpath, dirnames, filenames in os.walk(RAIZ):
        dirnames[:] = [d for d in dirnames if d not in EXCLUIR]
        if "index.html" in filenames:
            ruta = os.path.join(dirpath, "index.html")
            with open(ruta, encoding="utf-8") as fh:
                yield os.path.relpath(ruta, RAIZ).replace(os.sep, "/"), title(fh.read())


class Servicio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = leer(SERVICIO)

    def test_title_con_mantencion_web(self):
        tt = title(self.t)
        self.assertIn("Mantención web", tt)
        self.assertLessEqual(len(tt), 60)
        for clave in ("og:title", "twitter:title"):
            self.assertEqual(meta(self.t, clave), tt, clave)

    def test_h1_con_mantencion_web(self):
        h = h1s(self.t)
        self.assertEqual(len(h), 1)
        self.assertIn("Mantención web", h[0])

    def test_description_igual_en_meta_og_y_twitter(self):
        d = meta(self.t, "description")
        self.assertIsNotNone(d)
        self.assertLessEqual(len(d), 155)
        for clave in ("og:description", "twitter:description"):
            self.assertEqual(meta(self.t, clave), d, clave)

    def test_enlaza_al_articulo_con_que_incluye_la_mantencion(self):
        self.assertIn("qué incluye la mantención", anclas(contenido(self.t), ART_HREF))

    def test_faq_jsonld_igual_al_visible(self):
        ld = faq_jsonld(self.t)
        self.assertTrue(ld)
        self.assertEqual(ld, faq_visible(self.t))

    def test_ningun_monto_fuera_de_la_tabla(self):
        """Cotejo con precios-en-uf: la copia nueva no inventa montos."""
        texto = norm(re.sub(r"<style.*?</style>", " ", self.t, flags=re.S))
        montos = set(re.findall(r"(\d+(?:,\d+)?) UF", texto))
        self.assertTrue(montos)
        self.assertLessEqual(montos, {"1", "1,5", "2", "2,5", "3"})


class Articulo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = publicar.leer_borrador(os.path.join(RAIZ, ART_FUENTE))
        cls.t = leer("blog/%s/index.html" % ART_SLUG)

    def test_title_vuelve_a_la_pregunta(self):
        self.assertEqual(self.d["titulo"], ART_TITLE)
        self.assertEqual(title(self.t), ART_TITLE)
        self.assertNotIn("mantencion web", sin_tildes(self.d["titulo"]))

    def test_h1_es_la_pregunta(self):
        self.assertIn(PREGUNTA, self.d["h1"])
        self.assertEqual(h1s(self.t), [self.d["h1"]])

    def test_enlaza_al_servicio_con_mantencion_web(self):
        self.assertIn("mantención web", anclas(self.d["cuerpo"], SERVICIO_HREF))
        self.assertIn("mantención web", anclas(self.t, SERVICIO_HREF))


class UnaUrlPorIntencion(unittest.TestCase):
    def test_solo_el_servicio_lleva_mantencion_web_en_el_title(self):
        con = sorted(rel for rel, tt in titulos_publicables() if "mantencion web" in sin_tildes(tt))
        self.assertEqual(con, [SERVICIO])


class SinHostingIncluido(unittest.TestCase):
    def test_sin_frases_prohibidas_de_eng01(self):
        d = publicar.leer_borrador(os.path.join(RAIZ, ART_FUENTE))
        fuente = " ".join([d["titulo"], d["h1"], d["descripcion"], d["cuerpo"], json.dumps(d["faq"], ensure_ascii=False)])
        for nombre, texto in (("servicio", leer(SERVICIO)), ("articulo", leer("blog/%s/index.html" % ART_SLUG)),
                              ("fuente del articulo", fuente)):
            plano = sin_tildes(norm(texto))
            for frase in PROHIBIDAS:
                self.assertFalse(sin_tildes(frase) in plano, "%s: %s" % (nombre, frase))


if __name__ == "__main__":
    unittest.main()
