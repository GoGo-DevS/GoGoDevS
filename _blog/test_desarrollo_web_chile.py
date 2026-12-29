#!/usr/bin/env python3
"""/servicios/desarrollo-web/ apunta a "diseño y desarrollo web en Chile" (tanda SEO 28-12-2026).

POR QUE EXISTE
  El 28-12 entró una cotización de alguien que llegó buscando "desarrollo web
  chile". Search Console (90 días al 28-12): esa búsqueda cae solo en
  /servicios/desarrollo-web/ (103 impresiones, posición promedio 29,7; en
  escritorio 13-17, y en Google en vivo el 28-12 sale 8.º). OpenSEO Chile:
  "diseño web chile" 390 búsquedas al mes, "desarrollo web chile" 90 y
  "desarrollo web en chile" 90. La página no decía "diseño" en el título ni
  en el H1, y no tenía schema Service. Los tres primeros resultados ponen
  "Diseño y desarrollo web en Chile" en el título.

QUE REVISA
  - El título lleva "Diseño y desarrollo web en Chile" y og/twitter repiten el mismo.
  - El H1 conserva la frase "desarrollo web para empresas" (posición 5-8 en
    Search Console: no se pierde por el cambio).
  - El schema Service tiene los mismos precios "desde" que las tarjetas
    visibles (9, 14, 18 y 25 UF), en CLF, y apunta a la Organization.
  - Una URL por intención: ninguna otra página usa "Diseño y desarrollo web"
    en su título.

Uso:  python -B _blog/test_desarrollo_web_chile.py [--raiz RUTA] [-v]
"""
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

PAGINA = os.path.join("servicios", "desarrollo-web", "index.html")
EXCLUIR = {".git", ".github", "_blog", "_programados", "_tree", "docs", "node_modules", ".vscode"}


def leer(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
        return fh.read()


def jsonld(t):
    return [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]


def nodos(t):
    for bloque in jsonld(t):
        yield from bloque.get("@graph", [bloque])


class DesarrolloWebChile(unittest.TestCase):
    def setUp(self):
        self.t = leer(PAGINA)

    def test_titulo_con_diseno_y_desarrollo_web_en_chile(self):
        titulo = re.search(r"<title>(.*?)</title>", self.t, re.S).group(1)
        self.assertTrue(titulo.startswith("Diseño y desarrollo web en Chile"), titulo)
        for prop in ('property="og:title"', 'name="twitter:title"'):
            m = re.search(r'<meta %s content="([^"]*)"' % prop, self.t)
            self.assertIsNotNone(m, prop)
            self.assertEqual(m.group(1), titulo, prop)

    def test_h1_conserva_desarrollo_web_para_empresas(self):
        h1 = re.sub(r"<[^>]+>", "", re.search(r"<h1[^>]*>(.*?)</h1>", self.t, re.S).group(1))
        self.assertIn("desarrollo web para empresas", h1.lower())
        self.assertTrue(h1.startswith("Diseño y desarrollo web"), h1)

    def test_schema_service_con_los_precios_visibles(self):
        servicios = [n for n in nodos(self.t) if n.get("@type") == "Service"]
        self.assertEqual(len(servicios), 1, "falta el nodo Service (o hay más de uno)")
        s = servicios[0]
        self.assertEqual(s["provider"]["@id"], "https://www.gogodevs.cl/#organization")
        self.assertEqual(s["areaServed"]["name"], "Chile")
        self.assertEqual(s["offers"]["priceSpecification"]["priceCurrency"], "CLF")
        catalogo = {o["itemOffered"]["name"]: o["priceSpecification"]["minPrice"]
                    for o in s["hasOfferCatalog"]["itemListElement"]}
        for o in s["hasOfferCatalog"]["itemListElement"]:
            self.assertEqual(o["priceSpecification"]["priceCurrency"], "CLF")
        # Precios visibles: el h3 de cada tarjeta y su "Desde N UF" normal (no el de campaña).
        visibles = {}
        for nombre, precio in re.findall(
                r'<h3[^>]*>([^<]+)</h3>(?:(?!<h3).)*?<span data-campana-normal>Desde (\d+(?:,\d+)?) UF',
                self.t, re.S):
            visibles[nombre.strip()] = float(precio.replace(",", "."))
        self.assertEqual(len(visibles), 4, visibles)
        self.assertEqual(catalogo, visibles)
        self.assertEqual(s["offers"]["priceSpecification"]["minPrice"], min(visibles.values()))

    def test_ninguna_otra_pagina_usa_el_titulo(self):
        propia = os.path.join(RAIZ, PAGINA)
        for raiz, dirs, archivos in os.walk(RAIZ):
            dirs[:] = [d for d in dirs if d not in EXCLUIR]
            for a in archivos:
                ruta = os.path.join(raiz, a)
                if not a.endswith(".html") or os.path.samefile(ruta, propia):
                    continue
                with open(ruta, encoding="utf-8", errors="replace") as fh:
                    m = re.search(r"<title>(.*?)</title>", fh.read(), re.S)
                if m:
                    self.assertNotIn("diseño y desarrollo web", m.group(1).lower(), ruta)


if __name__ == "__main__":
    unittest.main()
