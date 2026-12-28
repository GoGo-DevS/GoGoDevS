#!/usr/bin/env python3
"""SEO de /servicios/agentes-ia/ (28-12-2026).

POR QUE EXISTE
  La pagina nacio el 28-12 (commit 83b78e8). Demanda en Chile (OpenSEO, 28-12):
  "agentes ia" 590 al mes, "agentes de ia" 480, "que es un agente de ia" 480,
  todas con KD bajo. La busqueda comercial "agentes de ia para empresas" la
  ganan agencias chilenas, y Google muestra "Cuanto cuesta un agente de IA" en
  las preguntas relacionadas: ningun competidor publica precio y nosotros si.
  Metodo de Jorge: la palabra principal es el ancla de los enlaces internos.

QUE REVISA
  - El H1 parte con "Agentes de IA para empresas" (la palabra principal).
  - La portada, /servicios/automatizacion-de-procesos/ y el articulo de
    WhatsApp enlazan a /servicios/agentes-ia/ con el texto exacto
    "agentes de IA para empresas". El articulo se revisa TAMBIEN en su
    borrador: publicar.py rehace /blog/<slug>/ desde _blog/programados/ en cada
    corrida, y un enlace puesto solo en el HTML publicado se borra al dia
    siguiente.
  - Una URL por intencion: ninguna pagina usa ese texto hacia otra URL.
  - El Service del JSON-LD trae el precio en UF (codigo ISO 4217 "CLF"):
    desde 6 de implementacion y desde 2,5 al mes, igual que el texto visible.
  - Cada pregunta del FAQPage existe tal cual en la pagina, y la del precio
    dice los mismos montos.
  - G-01: la pagina no publica ningun otro monto en UF.

Uso:  python -B _blog/test_agentes_ia.py [--raiz RUTA] [-v]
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

PAGINA = "servicios/agentes-ia/index.html"
DESTINO = "/servicios/agentes-ia/"
ANCLA = "agentes de IA para empresas"
ENLAZAN = [
    "index.html",
    "servicios/automatizacion-de-procesos/index.html",
    "blog/whatsapp-en-tu-sitio-web-sin-perder-pedidos/index.html",
    "_blog/programados/2026-10-20-whatsapp-en-tu-sitio-web-sin-perder-pedidos.html",
]
EXCLUIR = {".git", ".github", "_blog", "_programados", "_tree", "docs", "node_modules", ".vscode", "whatsapp-agentkit"}
ENLACE = re.compile(r'<a [^>]*href="([^"]*)"[^>]*>\s*%s\s*</a>' % re.escape(ANCLA), re.I)


def leer(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
        return fh.read()


def jsonld(t):
    return [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]


def visible(t):
    t = re.sub(r"<script\b.*?</script>|<style\b.*?</style>", " ", t, flags=re.S)
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))


class AgentesIA(unittest.TestCase):
    def setUp(self):
        self.t = leer(PAGINA)
        self.bloques = jsonld(self.t)

    def bloque(self, tipo):
        for b in self.bloques:
            if b.get("@type") == tipo:
                return b
        self.fail("la pagina no trae JSON-LD de tipo %s" % tipo)

    def test_h1_parte_con_la_palabra_principal(self):
        h1 = re.findall(r"<h1[^>]*>(.*?)</h1>", self.t, re.S)
        self.assertEqual(len(h1), 1, "debe haber un solo <h1>")
        self.assertTrue(h1[0].strip().lower().startswith(ANCLA.lower()), h1[0])

    def test_las_paginas_relacionadas_enlazan_con_la_palabra(self):
        for rel in ENLAZAN:
            hrefs = ENLACE.findall(leer(rel))
            self.assertEqual(hrefs, [DESTINO], "%s: enlaces con %r -> %r" % (rel, ANCLA, hrefs))

    def test_una_url_por_intencion(self):
        for base, dirs, archivos in os.walk(RAIZ):
            dirs[:] = [d for d in dirs if d not in EXCLUIR]
            for a in archivos:
                if not a.endswith(".html"):
                    continue
                ruta = os.path.join(base, a)
                with open(ruta, encoding="utf-8") as fh:
                    for href in ENLACE.findall(fh.read()):
                        self.assertEqual(href, DESTINO, "%s enlaza %r a %s" % (os.path.relpath(ruta, RAIZ), ANCLA, href))

    def test_service_trae_el_precio_en_uf(self):
        s = self.bloque("Service")
        oferta = s["offers"]
        self.assertEqual(oferta["priceCurrency"], "CLF")
        precios = {p["@type"]: p for p in oferta["priceSpecification"]}
        self.assertEqual(precios["PriceSpecification"]["minPrice"], 6)
        self.assertEqual(precios["UnitPriceSpecification"]["minPrice"], 2.5)
        self.assertEqual(precios["UnitPriceSpecification"]["unitCode"], "MON")
        for p in oferta["priceSpecification"]:
            self.assertEqual(p["priceCurrency"], "CLF")
        self.assertEqual(len(s["hasOfferCatalog"]["itemListElement"]), 3)
        texto = visible(self.t)
        self.assertIn("Desde 6 UF de implementación", texto)
        self.assertIn("2,5 UF al mes", texto)

    def test_faq_jsonld_calza_con_lo_visible(self):
        faq = self.bloque("FAQPage")
        resumenes = [html.unescape(s.strip()) for s in re.findall(r"<summary>(.*?)</summary>", self.t, re.S)]
        nombres = [q["name"] for q in faq["mainEntity"]]
        self.assertEqual(nombres, resumenes)
        precio = [q for q in faq["mainEntity"] if q["name"] == "Cuánto cuesta un agente de IA?"]
        self.assertEqual(len(precio), 1, "falta la pregunta del precio")
        respuesta = precio[0]["acceptedAnswer"]["text"]
        self.assertIn("6 UF", respuesta)
        self.assertIn("2,5 UF al mes", respuesta)
        self.assertIn(respuesta, visible(self.t))

    def test_no_publica_otros_montos(self):
        montos = set(re.findall(r"(\d+(?:,\d+)?) UF", visible(self.t)))
        self.assertEqual(montos, {"6", "2,5"}, "montos en UF publicados: %s" % sorted(montos))


if __name__ == "__main__":
    unittest.main()
