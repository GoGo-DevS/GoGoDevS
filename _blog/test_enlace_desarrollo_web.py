#!/usr/bin/env python3
"""Enlace "desarrollo web para empresas" en la portada (tanda SEO 10-12-2026).

POR QUE EXISTE
  Search Console (28 dias al 05-12): "servicios desarrollo web" y "desarrollo
  web para empresas" caen en /servicios/desarrollo-web/ en posicion 5,8-7,6
  con 12-13 impresiones cada una. La portada enlazaba al servicio solo con
  "Ver servicio" (tarjeta) y "Desarrollo web" (pie). Revision de GPT del 09-12:
  un enlace contextual con la frase, sin pagina nueva.

QUE REVISA
  - La bajada de la seccion Servicios de la portada enlaza a
    /servicios/desarrollo-web/ con el texto exacto "desarrollo web para empresas".
  - Es un solo enlace con ese texto en la portada (no se repite).
  - Una URL por intencion: ninguna otra pagina del sitio usa ese texto como
    ancla hacia otra URL.

Uso:  python -B _blog/test_enlace_desarrollo_web.py [--raiz RUTA] [-v]
"""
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

ANCLA = "desarrollo web para empresas"
DESTINO = "/servicios/desarrollo-web/"
EXCLUIR = {".git", ".github", "_blog", "_programados", "_tree", "docs", "node_modules", ".vscode"}
ENLACE = re.compile(r'<a [^>]*href="([^"]*)"[^>]*>\s*%s\s*</a>' % re.escape(ANCLA), re.I)


def leer(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
        return fh.read()


class EnlaceDesarrolloWeb(unittest.TestCase):
    def test_la_bajada_de_servicios_enlaza_con_la_frase(self):
        t = leer("index.html")
        i = t.find('id="home-serv-title"')
        self.assertGreater(i, 0, "no encontre la seccion Servicios de la portada")
        cabecera = t[i:t.find('class="svc-grid"', i)]
        m = ENLACE.search(cabecera)
        self.assertIsNotNone(m, "la bajada de Servicios no enlaza con el texto %r" % ANCLA)
        self.assertEqual(m.group(1), DESTINO)

    def test_un_solo_enlace_con_la_frase_en_la_portada(self):
        self.assertEqual(len(ENLACE.findall(leer("index.html"))), 1)

    def test_ninguna_pagina_usa_la_frase_hacia_otra_url(self):
        for raiz, dirs, archivos in os.walk(RAIZ):
            dirs[:] = [d for d in dirs if d not in EXCLUIR]
            for a in archivos:
                if not a.endswith(".html"):
                    continue
                ruta = os.path.join(raiz, a)
                with open(ruta, encoding="utf-8", errors="replace") as fh:
                    for href in ENLACE.findall(fh.read()):
                        self.assertEqual(href, DESTINO, "%s enlaza %r a %s" % (ruta, ANCLA, href))


if __name__ == "__main__":
    unittest.main()
