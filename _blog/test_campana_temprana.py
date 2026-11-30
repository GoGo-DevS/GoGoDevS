#!/usr/bin/env python3
"""Campana sin salto de diseno (CLS), 30-11-2026. Solo biblioteca estandar.

Lighthouse midio CLS 0,917 en la portada: campana.js (defer) mostraba la franja y
la seccion de Navidad despues de pintar. Ahora un script en linea del <head> marca
<html> antes del primer cuadro y style.css muestra los bloques. Se prueba que:
- toda pagina publicada que carga campana.js trae el script una sola vez, en el
  <head>, con las MISMAS fechas que campana.js (un solo lugar donde cambiarlas);
- el contrato de seguridad sigue: los bloques nacen [hidden] y la regla que los
  muestra depende de la clase que solo pone el script dentro de la ventana;
- la funcion pone, actualiza y saca el bloque como corresponde.
"""
import os
import re
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import sitio_comun  # noqa: E402

RAIZ = sitio_comun.RAIZ


def paginas_con_campana():
    for rel, ruta in sitio_comun.paginas():
        if rel.startswith("_blog/") or rel in sitio_comun.FUERA:
            continue
        t = sitio_comun._leer(ruta)
        if "campana.js" in t and sitio_comun.FOOTER_RE.search(t):
            yield rel, t


class EnElSitio(unittest.TestCase):

    def test_cada_pagina_con_campana_trae_el_script_en_el_head_con_las_fechas_de_campana_js(self):
        deco, oferta, tema = sitio_comun.fechas_campana()
        self.assertTrue(oferta, "no se leyeron las fechas de campana.js")
        vistas = 0
        for rel, t in paginas_con_campana():
            vistas += 1
            head = t.split("</head>", 1)[0]
            self.assertEqual(head.count("<!-- campana-temprano -->"), 1, rel)
            self.assertIn('new Date("%s")&&d<=new Date("%s"))h.classList.add("campana-activa")' % oferta, head, rel)
            self.assertIn('h.classList.add("%s")' % tema, head, rel)
        self.assertGreater(vistas, 30)

    def test_el_contrato_de_seguridad_sigue_y_la_regla_depende_de_la_clase(self):
        css = sitio_comun._leer(os.path.join(RAIZ, "assets", "css", "style.css"))
        self.assertIn("[data-campana][hidden],\n[data-campana-normal][hidden] { display: none !important; }",
                      css.replace("\r\n", "\n"))
        for regla in ("html.campana-activa [data-campana][hidden]",
                      "html.campana-activa .campana-barra[data-campana][hidden] { display: flex !important; }",
                      "html.campana-activa [data-campana-normal] { display: none !important; }"):
            self.assertIn(regla, css)
        # Ninguna regla muestra un bloque de campana SIN la clase.
        self.assertNotRegex(css, r"(?m)^\s*\[data-campana\]\[hidden\][^,]*\{\s*display:\s*(block|flex|inline)")
        portada = sitio_comun._leer(os.path.join(RAIZ, "index.html"))
        self.assertIn('<div class="campana-barra" data-campana hidden>', portada)

    def test_el_css_versionado_es_el_nuevo(self):
        portada = sitio_comun._leer(os.path.join(RAIZ, "index.html"))
        self.assertIn("style.css?v=" + sitio_comun.CSS_VERSION, portada)


class Funcion(unittest.TestCase):

    BASE = '<html><head><title>x</title></head><body><script src="/assets/js/campana.js" defer></script></body></html>'

    def test_pone_actualiza_y_saca(self):
        con = sitio_comun.con_campana_temprana(self.BASE)
        self.assertEqual(con.count("<!-- campana-temprano -->"), 1)
        self.assertLess(con.index("<!-- campana-temprano -->"), con.index("</head>"))
        self.assertEqual(sitio_comun.con_campana_temprana(con), con, "aplicar dos veces no duplica")
        vieja = con.replace("campana-activa", "otra-clase")
        self.assertEqual(sitio_comun.con_campana_temprana(vieja), con, "un bloque viejo se actualiza")
        sin_js = con.replace('<script src="/assets/js/campana.js" defer></script>', "")
        self.assertNotIn("campana-temprano", sitio_comun.con_campana_temprana(sin_js))


if __name__ == "__main__":
    unittest.main()
