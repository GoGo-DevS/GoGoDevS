#!/usr/bin/env python3
"""Pruebas de la tanda SEO del 16-11-2026 (solo biblioteca estandar).

POR QUE EXISTE
  Search Console (08-14 nov) mostro tres URLs con impresiones y 0 clics:
  /blog/mercado-pago-o-webpay-tienda-online/, /servicios/integraciones/ y
  /blog/que-incluye-la-mantencion-de-una-pagina-web/. Al revisarlas aparecieron
  afirmaciones que el negocio no puede respaldar (Webpay Plus "en produccion",
  respuesta automatica a comentarios de Instagram "en produccion", "toda tienda
  incluye pago real", "la base tecnica de SEO se cuida" dentro de la mantencion)
  y una pagina de servicio con el mismo title que un articulo del blog.
  Estas pruebas fijan lo corregido para que no vuelva.

QUE REVISA
  - /servicios/integraciones/: title propio (sin "Mercado Pago o Webpay", que es
    del articulo), largo de title y description, un solo H1, lo que se presenta
    "en produccion" solo nombra integraciones verificadas y enlaza a su caso, y
    el FAQPage del JSON-LD es igual al FAQ visible.
  - Articulo Mercado Pago: la description nueva esta igual en la fuente, el
    HTML (meta, og, twitter, JSON-LD) y la tarjeta del indice del blog.
  - Articulo mantencion: sin la promesa de SEO que la oferta no incluye, los
    precios del FAQ son exactamente los de la tabla de /servicios/mantencion-web/
    y no promete mantencion ni hosting gratis.
  - Los dos articulos: el HTML generado corresponde a su fuente de
    _blog/programados/ (cuerpo, FAQ, wordCount), como lo dejaria publicar.py.

Uso:  python -B _blog/test_seo_semana_16_11.py [--raiz RUTA] [-v]
"""
import html
import json
import os
import re
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import publicar  # noqa: E402  (solo funciones puras: leer_borrador, contar_palabras, bloque_faq)

RAIZ = os.path.dirname(AQUI)
if "--raiz" in sys.argv:
    i = sys.argv.index("--raiz")
    RAIZ = os.path.abspath(sys.argv[i + 1])
    del sys.argv[i:i + 2]

INTEGRACIONES = "servicios/integraciones/index.html"
MANTENCION_SERVICIO = "servicios/mantencion-web/index.html"
MP_SLUG = "mercado-pago-o-webpay-tienda-online"
MP_FUENTE = "_blog/programados/2026-10-08-mercado-pago-o-webpay-tienda-online.html"
MANT_SLUG = "que-incluye-la-mantencion-de-una-pagina-web"
MANT_FUENTE = "_blog/programados/2026-10-16-que-incluye-la-mantencion-de-una-pagina-web.html"
EXCLUIR = {".git", ".github", "_blog", "_programados", "_tree", "docs", "node_modules", ".vscode"}


def leer(rel):
    with open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
        return fh.read()


def norm(texto):
    texto = html.unescape(re.sub(r"<[^>]+>", " ", texto))
    return re.sub(r"\s+", " ", texto).strip()


def title(t):
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    return html.unescape(m.group(1).strip()) if m else ""


def meta(t, nombre):
    m = re.search(r'<meta (?:name|property)="%s" content="([^"]*)"' % re.escape(nombre), t)
    return html.unescape(m.group(1)) if m else None


def jsonld(t):
    return [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S)]


def nodos(objs):
    for o in objs:
        yield o
        for n in o.get("@graph", []):
            yield n


def faq_jsonld(t):
    for n in nodos(jsonld(t)):
        if n.get("@type") == "FAQPage":
            return [(q["name"], q["acceptedAnswer"]["text"]) for q in n["mainEntity"]]
    return []


def faq_visible(t):
    return [(norm(q), norm(a)) for q, a in
            re.findall(r'<details class="faq-item">\s*<summary>(.*?)</summary>\s*<p>(.*?)</p>', t, re.S)]


def seccion(t, etiqueta_id):
    """HTML de la <section aria-labelledby=etiqueta_id> hasta su </section>."""
    i = t.find('aria-labelledby="%s"' % etiqueta_id)
    if i < 0:
        return ""
    return t[i:t.find("</section>", i)]


def bloque_hero_card(t):
    i = t.find('<div class="hero-card">')
    return t[i:t.find("</aside>", i)] if i >= 0 else ""


def existe(href):
    ruta = href.split("#")[0].split("?")[0].lstrip("/")
    return os.path.isfile(os.path.join(RAIZ, ruta, "index.html"))


def titulos_publicables():
    for dirpath, dirnames, filenames in os.walk(RAIZ):
        dirnames[:] = [d for d in dirnames if d not in EXCLUIR]
        if "index.html" in filenames:
            ruta = os.path.join(dirpath, "index.html")
            rel = os.path.relpath(ruta, RAIZ).replace(os.sep, "/")
            with open(ruta, encoding="utf-8") as fh:
                yield rel, title(fh.read())


class Integraciones(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = leer(INTEGRACIONES)
        cls.visible = norm(re.sub(r"<script.*?</script>|<style.*?</style>", " ", cls.t, flags=re.S))

    def test_title_propio_y_largo(self):
        tt = title(self.t)
        self.assertEqual(tt, "Integrar Mercado Pago y WhatsApp en tu página web | GoGoDevS")
        self.assertLessEqual(len(tt), 60)
        self.assertNotIn("Mercado Pago o Webpay", tt, "esa intencion la atiende el articulo del blog")
        for clave in ("og:title", "twitter:title"):
            self.assertNotIn("Mercado Pago o Webpay", meta(self.t, clave) or "", clave)

    def test_un_solo_title_para_mercado_pago_o_webpay(self):
        """Una URL por intencion: solo el articulo lleva "Mercado Pago o Webpay" en el title."""
        con = sorted(rel for rel, tt in titulos_publicables() if "mercado pago o webpay" in tt.lower())
        self.assertEqual(con, ["blog/%s/index.html" % MP_SLUG])

    def test_description(self):
        d = meta(self.t, "description")
        self.assertIsNotNone(d)
        self.assertLessEqual(len(d), 155)
        self.assertIn("Mercado Pago Checkout Pro", d)
        self.assertNotIn("Webpay", d, "Webpay no tiene una integracion en produccion que mostrar")

    def test_un_solo_h1(self):
        self.assertEqual(len(re.findall(r"<h1[\s>]", self.t)), 1)

    def test_webpay_en_produccion_sin_nombrar_un_caso_sin_permiso(self):
        """28-11-2026: Webpay Plus SI cobra en produccion desde el 21-10 en una tienda
        WooCommerce que mantenemos (compra real validada). Se dice en el FAQ y en el
        parrafo de checkout, sin nombrar a la tienda: no tiene pagina de caso (ENG-04,
        guarda de permiso), por eso tampoco va en las tarjetas de ejemplos."""
        frase = "Webpay Plus (Transbank), que cobra en producción desde octubre de 2026 en una tienda WooCommerce"
        self.assertIn(frase, self.visible)
        respuestas = json.dumps(faq_jsonld(self.t), ensure_ascii=False)
        self.assertIn(frase, respuestas)
        self.assertNotIn("vizo", (self.visible + respuestas).lower())

    def test_en_produccion_solo_lo_verificado(self):
        """Lo que se presenta como construido y en produccion: sin Webpay (no tiene caso
        publicado que mostrar; ver la prueba de arriba) ni respuesta automatica a
        comentarios de Instagram (espera la revision de Meta)."""
        for nombre, bloque in (("hero", bloque_hero_card(self.t)), ("ejemplos", seccion(self.t, "ejemplos-title"))):
            self.assertTrue(bloque, nombre)
            texto = norm(bloque).lower()
            self.assertNotIn("webpay", texto, nombre)
            self.assertNotIn("coment", texto, nombre)

    def test_sin_automatizacion_de_instagram_sin_respaldo(self):
        objetivo = (self.visible + " " + json.dumps(faq_jsonld(self.t), ensure_ascii=False)).lower()
        for frase in ("cuando alguien comenta", "responde solo"):
            self.assertNotIn(frase, objetivo)

    def test_sin_afirmaciones_universales_de_tiendas(self):
        self.assertNotIn("toda tienda que construimos", self.visible.lower())

    def test_ejemplos_enlazan_a_su_caso(self):
        bloque = seccion(self.t, "ejemplos-title")
        hrefs = re.findall(r'href="(/proyectos/[^"]+)"', bloque)
        for caso in ("/proyectos/medina4x4/", "/proyectos/popi/", "/proyectos/voa-chile/"):
            self.assertIn(caso, hrefs)
        for h in hrefs:
            self.assertTrue(existe(h), h)
        # Mercado Pago "en produccion" va pegado a su caso real
        tarjeta_mp = re.search(r"<h3>Mercado Pago Checkout Pro</h3>(.*?)</article>", bloque, re.S)
        self.assertIsNotNone(tarjeta_mp)
        self.assertIn('href="/proyectos/medina4x4/"', tarjeta_mp.group(1))

    def test_tarjeta_de_whatsapp_dice_lo_que_publica_el_caso(self):
        """En Popi el pedido se toma en el sitio y despues se coordina por WhatsApp
        (templates/catalogo/checkout.html del repo popi); el carrito no lo "envia
        al WhatsApp". El titulo de la tarjeta es la frase del propio caso."""
        bloque = seccion(self.t, "ejemplos-title")
        tarjeta = re.search(r'<h3>([^<]*)</h3>(?:(?!</article>).)*href="/proyectos/popi/"', bloque, re.S)
        self.assertIsNotNone(tarjeta)
        self.assertIn(tarjeta.group(1), norm(leer("proyectos/popi/index.html")))
        self.assertNotIn("envía al whatsapp", self.visible.lower())

    def test_hub_de_servicios_no_ofrece_la_automatizacion_de_instagram(self):
        """La tarjeta de Integraciones en /servicios/ decia "WhatsApp automatizado,
        incluso desde Instagram": lo mismo que se saco de la pagina."""
        hub = leer("servicios/index.html")
        i = hub.find("<h3>Integraciones</h3>")
        self.assertGreater(i, 0)
        tarjeta = norm(hub[i:hub.find("</article>", i)]).lower()
        self.assertNotIn("instagram", tarjeta)
        self.assertIn("whatsapp", tarjeta)

    def test_faq_jsonld_igual_al_visible(self):
        ld = faq_jsonld(self.t)
        vis = faq_visible(self.t)
        self.assertTrue(ld)
        self.assertEqual([(norm(q), norm(a)) for q, a in ld], vis)


class Articulo:
    """Comprobaciones comunes: el HTML generado corresponde a la fuente."""
    slug = fuente = None

    @classmethod
    def setUpClass(cls):
        cls.d = publicar.leer_borrador(os.path.join(RAIZ, cls.fuente))
        cls.t = leer("blog/%s/index.html" % cls.slug)

    def test_title_y_description_iguales_a_la_fuente(self):
        self.assertEqual(title(self.t), self.d["titulo"])
        self.assertLessEqual(len(self.d["titulo"]), 60)
        self.assertLessEqual(len(self.d["descripcion"]), 155)
        for clave in ("description", "og:description", "twitter:description"):
            self.assertEqual(meta(self.t, clave), self.d["descripcion"], clave)

    def test_jsonld_igual_a_la_fuente(self):
        post = next(n for n in nodos(jsonld(self.t)) if n.get("@type") == "BlogPosting")
        self.assertEqual(post["description"], self.d["descripcion"])
        self.assertEqual(post["headline"], self.d["h1"])
        self.assertEqual(post["wordCount"], publicar.contar_palabras(self.d))
        self.assertEqual(post["dateModified"], self.d["modificado"].isoformat())
        self.assertEqual(faq_jsonld(self.t), [(q, publicar.texto_plano(a)) for q, a in self.d["faq"]])

    def test_cuerpo_y_faq_visibles_iguales_a_la_fuente(self):
        self.assertIn(self.d["cuerpo"], self.t.replace("\r\n", "\n"))
        self.assertIn(publicar.bloque_faq(self.d), self.t.replace("\r\n", "\n"))

    def test_tarjeta_del_indice(self):
        indice = leer("blog/index.html")
        m = re.search(r'href="/blog/%s/".*?<p>(.*?)</p>' % re.escape(self.slug), indice, re.S)
        self.assertIsNotNone(m)
        self.assertEqual(html.unescape(m.group(1)), self.d["descripcion"])


class ArticuloMercadoPago(Articulo, unittest.TestCase):
    slug, fuente = MP_SLUG, MP_FUENTE

    def test_description_responde_la_busqueda(self):
        """Consultas reales (GSC 28 d): "alternativa a webpay", "alternativas a
        mercado pago", "mercado pago es webpay"."""
        d = self.d["descripcion"]
        self.assertEqual(d, "Mercado Pago no es Webpay: en qué se diferencian, cuál conviene a tu tienda "
                            "online en Chile, qué alternativas hay a los dos y qué probar antes.")
        self.assertIn("alternativas", self.d["titulo"].lower())

    def test_alternativas_a_los_dos(self):
        self.assertIn("<h2>¿Qué alternativas a Webpay y a Mercado Pago hay en Chile?</h2>", self.d["cuerpo"])
        preguntas = [q for q, _ in self.d["faq"]]
        self.assertIn("¿Qué alternativas hay a Webpay y a Mercado Pago?", preguntas)


class ArticuloMantencion(Articulo, unittest.TestCase):
    slug, fuente = MANT_SLUG, MANT_FUENTE

    def test_sin_promesa_de_seo_que_la_oferta_no_incluye(self):
        for texto in (self.d["cuerpo"], self.t):
            self.assertNotIn("La base técnica de SEO", texto)

    def test_precios_del_faq_son_los_de_la_tabla_de_mantencion(self):
        """Cotejo con la oferta vigente: los montos del FAQ de precio son exactamente
        los de la tabla de /servicios/mantencion-web/."""
        servicio = leer(MANTENCION_SERVICIO)
        tabla = re.search(r'<table class="price-table".*?</table>', servicio, re.S)
        self.assertIsNotNone(tabla)
        en_tabla = set(re.findall(r"Desde (\d+(?:,\d+)?) UF al mes", norm(tabla.group(0))))
        respuesta = dict(self.d["faq"])["¿Cuánto cuesta una mantención web?"]
        en_faq = set(re.findall(r"(\d+(?:,\d+)?) UF", respuesta))
        self.assertEqual(en_tabla, {"1", "1,5", "2", "2,5", "3"})
        self.assertEqual(en_faq, en_tabla)

    def test_sin_mantencion_ni_hosting_gratis(self):
        prohibido = re.compile(
            r"gratis|gratuit|de regalo|sin costo|primer a[nñ]o|hosting incluido|"
            r"incluye(?:n)? (?:el |tu )?hosting|hosting(?:,| y) monitoreo|hosting pagado", re.I)
        for nombre, texto in (("fuente", self.d["cuerpo"] + json.dumps(self.d["faq"], ensure_ascii=False)
                               + self.d["descripcion"]), ("html", norm(self.t))):
            self.assertIsNone(prohibido.search(texto), "%s: %s" % (nombre, prohibido.search(texto)))


if __name__ == "__main__":
    unittest.main()
