#!/usr/bin/env python3
"""Pruebas de _blog/lastmod.py (ENG-12), solo biblioteca estandar y sin red."""
import datetime as dt
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lastmod  # noqa: E402

S = lastmod.SITIO
HOY = dt.date(2026, 11, 28)
PAG = '<html><main id="m"><h1>Servicio</h1><p>Texto</p></main><footer class="site-footer">pie v1</footer></html>'


def sitemap(*urls, nl="\n"):
    cuerpo = "".join("  <url>%s    <loc>%s</loc>%s%s    <changefreq>weekly</changefreq>%s  </url>%s"
                     % (nl, loc, nl, ("    <lastmod>%s</lastmod>%s" % (lm, nl)) if lm else "", nl, nl)
                     for loc, lm in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>%s<urlset>%s%s</urlset>%s' % (nl, nl, cuerpo, nl)


class Calcular(unittest.TestCase):

    def test_sin_cambio_de_main_queda_la_fecha_guardada(self):
        loc = S + "/servicios/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-11-03"}}
        nuevo, est, cambiadas = lastmod.calcular(sitemap((loc, "2026-10-07")), estado, HOY, lambda l: PAG)
        self.assertIn("<lastmod>2026-11-03</lastmod>", nuevo)
        self.assertEqual(cambiadas, [])
        self.assertEqual(est, estado)

    def test_cambio_de_main_pone_hoy(self):
        loc = S + "/servicios/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-11-03"}}
        otra = PAG.replace("Texto", "Texto nuevo")
        nuevo, est, cambiadas = lastmod.calcular(sitemap((loc, "2026-11-03")), estado, HOY, lambda l: otra)
        self.assertIn("<lastmod>2026-11-28</lastmod>", nuevo)
        self.assertEqual(cambiadas, [loc])
        self.assertEqual(est[loc]["fecha"], "2026-11-28")

    def test_el_pie_y_los_espacios_no_cuentan(self):
        loc = S + "/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-10-07"}}
        otra = PAG.replace("pie v1", "pie v2").replace("<p>", "\r\n  <p>")
        nuevo, _, cambiadas = lastmod.calcular(sitemap((loc, "2026-10-07")), estado, HOY, lambda l: otra)
        self.assertEqual(cambiadas, [])
        self.assertIn("<lastmod>2026-10-07</lastmod>", nuevo)

    def test_articulo_editado_sin_tocar_modificado_recibe_hoy(self):
        # El caso real del 15-12: el articulo de mantencion cambio su title el 23-11
        # y publicar.py lo seguia fechando con su `modificado: 2026-11-10`.
        loc = S + "/blog/un-articulo/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-11-10"}}
        otra = PAG.replace("Texto", "Texto nuevo")
        nuevo, est, cambiadas = lastmod.calcular(sitemap((loc, "2026-11-10")), estado, HOY, lambda l: otra)
        self.assertIn("<lastmod>2026-11-28</lastmod>", nuevo)
        self.assertEqual(cambiadas, [loc])

    def test_en_el_blog_publicar_no_hace_retroceder_la_fecha(self):
        # publicar.py corre antes que --aplicar y reescribe el lastmod con `modificado:`.
        loc = S + "/blog/un-articulo/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-11-23"}}
        nuevo, est, cambiadas = lastmod.calcular(sitemap((loc, "2026-11-10")), estado, HOY, lambda l: PAG)
        self.assertIn("<lastmod>2026-11-23</lastmod>", nuevo)
        self.assertEqual(cambiadas, [])
        self.assertEqual(est, estado)

    def test_en_el_blog_un_modificado_mas_nuevo_se_respeta(self):
        loc = S + "/blog/un-articulo/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-11-23"}}
        nuevo, est, _ = lastmod.calcular(sitemap((loc, "2026-12-01")), estado, HOY, lambda l: PAG)
        self.assertIn("<lastmod>2026-12-01</lastmod>", nuevo)
        self.assertEqual(est[loc]["fecha"], "2026-11-23")

    def test_fuera_del_blog_manda_solo_el_main(self):
        # Sin segundo dueno: un lastmod mas nuevo a mano no se queda.
        loc = S + "/servicios/"
        estado = {loc: {"huella": lastmod.huella_main(PAG), "fecha": "2026-11-03"}}
        nuevo, _, _ = lastmod.calcular(sitemap((loc, "2026-12-01")), estado, HOY, lambda l: PAG)
        self.assertIn("<lastmod>2026-11-03</lastmod>", nuevo)

    def test_url_sin_lastmod_lo_recibe_respetando_crlf(self):
        loc = S + "/paginas-web-por-rubro/"
        nuevo, _, cambiadas = lastmod.calcular(sitemap((loc, None), nl="\r\n"), {}, HOY, lambda l: PAG)
        self.assertIn("<loc>%s</loc>\r\n    <lastmod>2026-11-28</lastmod>\r\n" % loc, nuevo)
        self.assertNotIn("\n\n", nuevo.replace("\r\n", "\n").replace("</urlset>\n", ""))
        self.assertEqual(cambiadas, [loc])

    def test_sin_archivo_no_se_toca(self):
        loc = S + "/no-existe/"
        sm = sitemap((loc, "2026-10-07"))
        nuevo, _, _ = lastmod.calcular(sm, {}, HOY, lambda l: None)
        self.assertEqual(nuevo, sm)


class Repo(unittest.TestCase):
    """Sobre el repo real: el sitemap y el estado coinciden con el <main> de hoy."""

    def test_el_sitemap_refleja_el_main_actual(self):
        self.assertEqual(lastmod.revisar(), [])

    def test_ninguna_pagina_gestionada_queda_en_la_fecha_vieja_por_defecto(self):
        estado = lastmod.cargar_estado()
        self.assertGreater(len(estado), 30)
        fechas = sorted({v["fecha"] for v in estado.values()})
        self.assertGreater(len(fechas), 3, "si todas tienen la misma fecha, la carga inicial no leyo el historial")

    def test_el_blog_esta_en_el_estado(self):
        estado = lastmod.cargar_estado()
        blog = [u for u in estado if lastmod.es_blog(u)]
        self.assertGreater(len(blog), 30)
        self.assertGreater(len({estado[u]["fecha"] for u in blog}), 3)

    def test_el_articulo_de_mantencion_declara_su_cambio_del_23_11(self):
        loc = S + "/blog/que-incluye-la-mantencion-de-una-pagina-web/"
        with open(lastmod.SITEMAP, encoding="utf-8") as f:
            sm = f.read()
        bloque = next(m.group(1) for m in lastmod.URL_RE.finditer(sm) if "<loc>%s</loc>" % loc in m.group(1))
        self.assertGreaterEqual(lastmod._fecha_en(bloque), "2026-11-23")


if __name__ == "__main__":
    unittest.main()
