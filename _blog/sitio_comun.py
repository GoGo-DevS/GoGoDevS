# -*- coding: utf-8 -*-
"""Lo que se repite en TODAS las paginas de gogodevs.cl, escrito una sola vez.

POR QUE EXISTE (auditoria SEO del 14-10-2026, metodo /seo-gogodevs)
El footer estaba copiado a mano en cada pagina y habia 31 versiones distintas
en 40 paginas: el de la home no enlazaba al blog, el de los casos no enlazaba
a los servicios, ninguno enlazaba a los casos uno por uno, y la mitad decia
"(c) 2025". Para Google, el footer es el enlazado interno que esta en todas las
paginas: el lugar donde mas pesa que este completo.

Y los casos tenian como H1 solo la marca ("Medina4x4"), sin decir de que
rubro son. El H1 ahora dice marca + rubro, y el footer enlaza cada caso con
ese mismo H1 como texto (regla de Jorge Urzua: la miga y el enlace = el H1).

    python _blog/sitio_comun.py --aplicar     escribe footer, H1 y titles
    python _blog/sitio_comun.py --revisar     falla si alguna pagina se desvio

verificar.py corre --revisar antes de cada deploy del blog.
"""
import html
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 30-11-2026: el CSS suma la historia 3D de la portada (y antes, ese mismo dia, las reglas de la
# campana que se ve desde el primer cuadro). Si el CSS cambia y la version no, quien lo tenia
# guardado sigue con el viejo: la portada nueva saldria sin sus estilos.
# 20-12-2026: fuente de reserva ajustada en todas las declaraciones de Montserrat (CLS de la portada).
# 20-12-2026 (tarde): contrastes del footer y del skip-link, y fuera el grano.
# 21-12-2026: entrada atada al scroll en celular (.gg-entra-scroll, con main.js?v=20261221-scroll).
CSS_VERSION = "20261221-scroll"
# Los scripts se versionan igual que el CSS: medicion.js iba SIN versión, y el
# navegador que lo tenía guardado seguía midiendo sin pedir consentimiento.
# 11-11-2026: medicion.js expone window.gtag con consentimiento (el tree_click
# de /links/ y /t/ no salia) y respeta data-tree-cliente.
# 30-11-2026: chat-widget.js espera a que pase la historia 3D antes de abrirse solo.
JS_VERSION = {"medicion.js": "20261116-movil", "chat-widget.js": "20261130-3d"}
# 09-12-2026: tema claro en todo el sitio (la portada lo estreno con portada-clara.css).
# Va DESPUES de style.css en cada pagina que lo carga, salvo la portada, que tiene su hoja.
# 20-12-2026: identidad sticker al final de tema-claro.css (y Anton en la fuente de cada pagina).
# 20-12-2026 (tarde): gris suave y texto del CTA azul con contraste AA.
TEMA_VERSION = "20261221-casos"
TEMA_LINK = '<link rel="stylesheet" href="/assets/css/tema-claro.css?v=%s">' % TEMA_VERSION
TEMA_RE = re.compile(r'\r?\n?[ \t]*<link rel="stylesheet" href="/assets/css/tema-claro\.css(?:\?v=[0-9A-Za-z_-]+)?">')
STYLE_LINK_RE = re.compile(r'([ \t]*)(<link[^>]*href="/?assets/css/style\.css\?v=[0-9A-Za-z_-]+"[^>]*>)(\r?\n)?')


def con_tema_claro(texto):
    """Inserta (o reubica) la hoja del tema claro justo despues de style.css."""
    sin = TEMA_RE.sub("", texto)
    # La portada lleva mas clases en <body> ("portada-clara sticker"): se busca la clase, no el atributo exacto.
    if re.search(r'<body[^>]*class="[^"]*\bportada-clara\b', sin) or not STYLE_LINK_RE.search(sin):
        return sin
    salto = "\r\n" if "\r\n" in sin else "\n"
    return STYLE_LINK_RE.sub(lambda m: m.group(1) + m.group(2) + salto + m.group(1) + TEMA_LINK + (m.group(3) or ""),
                             sin, count=1)

# slug -> (marca, rubro). El rubro sale de la descripcion de cada caso, no se
# inventa: si un caso no dice su rubro, dice lo que si es ("marca gastronomica").
CASOS = [
    ("medina4x4", "Medina4x4", "tienda online de repuestos 4x4"),
    ("villarreal", "Comercial Villarreal", "ecommerce de repuestos automotrices"),
    ("ruta-motors", "Ruta Motors", "catálogo web para automotora de camionetas"),
    ("popi", "Popi Uniformes Clínicos", "ecommerce de uniformes clínicos"),
    ("dulcecita", "Dulcecita", "tienda online de repostería"),
    ("punto-parcelas", "Punto Parcelas", "página web para venta de parcelas"),
    ("salon-amanda", "Salón Amanda", "página web para salón de belleza con reservas"),
    ("puas-tatuajes", "Púas Tatuajes", "página web para estudio de tatuajes"),
    ("saferoom", "SafeRoom Chile", "plataforma web de seguridad residencial"),
    ("voa-chile", "VOA Chile", "página web de transporte y turismo"),
    ("travesia-logistica", "Travesía Logística", "página web para empresa de logística"),
    ("fco-climatizacion", "FCO Climatización", "página web para empresa de climatización"),
    ("mida", "MIDA", "página web para mantención de salas de bombas y calderas"),
    ("sindicato-aza", "Sindicato AZA", "sitio web para sindicato"),
    ("la-dolce-mammina", "La Dolce Mammina", "sitio web para marca gastronómica"),
    ("max-services-spa", "MAX SERVICES SPA", "sitio web corporativo de servicios"),
]

SERVICIOS = [
    ("desarrollo-web", "Desarrollo web"),
    ("ecommerce", "Ecommerce"),
    ("sistemas-a-medida", "Sistemas a medida"),
    ("apps-a-medida", "Apps a medida"),
    ("automatizacion-de-procesos", "Automatización de procesos"),
    ("agentes-ia", "Agentes de IA"),  # 28-12-2026: agentes con cuota mensual (motor A)
    ("integraciones", "Integraciones de pago"),
    ("mantencion-web", "Mantención web"),
    ("webs-con-animacion-3d", "Webs con animación 3D"),
    ("link-en-bio", "Link en bio (Tree)"),
    ("seo-tecnico", "SEO técnico"),
    ("consultoria", "Consultoría / auditoría"),
]

GUIAS = [
    ("/cuanto-cuesta-una-pagina-web-chile/", "¿Cuánto cuesta una página web en Chile?"),
    ("/blog/que-pedirle-a-una-empresa-de-desarrollo-web/", "Qué pedirle a una empresa de desarrollo web"),
    ("/blog/catalogo-o-tienda-online/", "¿Catálogo o tienda online?"),
    ("/blog/mercado-pago-o-webpay-tienda-online/", "Mercado Pago o Webpay"),
    ("/blog/software-a-medida-o-herramienta-generica/", "Software a medida o herramienta ya hecha"),
    ("/blog/", "Todas las guías del blog"),
]

# RUBROS (tandas 3 y 4 del piloto, 16-10-2026): cada rubro con sus casos reales y
# la guia del blog que le corresponde. La guia se enlaza SOLO si ya esta
# publicada (existe blog/<slug>/index.html): el blog diario publica una por dia
# y el workflow corre --aplicar despues de publicar, asi que el enlace aparece
# solo el dia que la guia sale. Un rubro sin caso real no entra (regla 2 del
# metodo: no se publica una pagina vacia). Sin "abogados" ni "restaurantes"
# hasta tener uno.
RUBROS = [
    ("salon-de-belleza", "Página web para salón de belleza", ["salon-amanda"], "pagina-web-salon-de-belleza"),
    ("venta-de-parcelas", "Página web para venta de parcelas", ["punto-parcelas"], "sitio-web-venta-de-parcelas"),
    ("repuestos-automotrices", "Tienda online de repuestos automotrices", ["medina4x4", "villarreal"], "ecommerce-repuestos-automotrices"),
    ("ropa-y-uniformes", "Tienda online de ropa y uniformes", ["popi"], "tienda-online-ropa-tallas-colores"),
    ("pasteleria-y-reposteria", "Tienda online de pastelería y repostería", ["dulcecita", "la-dolce-mammina"], "tienda-online-pasteleria-reposteria"),
    ("climatizacion", "Página web para empresa de climatización", ["fco-climatizacion"], "pagina-web-empresa-climatizacion"),
    ("transporte-y-logistica", "Página web para transporte, turismo y logística", ["voa-chile", "travesia-logistica"], "pagina-web-empresa-de-transporte-y-turismo"),
    ("sindicatos", "Sitio web para sindicatos", ["sindicato-aza"], "sitio-web-para-sindicatos"),
    ("estudio-de-tatuajes", "Página web para estudio de tatuajes", ["puas-tatuajes"], None),
    ("seguridad", "Plataforma web para empresa de seguridad", ["saferoom"], None),
    # 21-12-2026: casos nuevos, sin guia del blog todavia.
    ("automotoras", "Catálogo web para automotoras", ["ruta-motors"], None),
    ("mantencion-industrial", "Página web para empresas de mantención industrial", ["mida"], None),
]
HUB = "paginas-web-por-rubro"
HUB_H1 = "Páginas web por rubro"

# LANDINGS (tanda SEO 03-11-2026): la pagina de servicio de un rubro, hija del
# hub, para la busqueda comercial ("pagina web para inmobiliarias", "pagina web
# para peluqueria"). Se escriben a mano en /paginas-web-por-rubro/<slug>/ y aca
# solo se enlazan: hub > landing > hub, y caso > landing. El texto del enlace es
# el H1 de la landing (regla de Jorge), leido del archivo. Si el archivo no
# existe, no se enlaza: nunca un enlace a un 404.
LANDINGS = {
    "salon-de-belleza": "peluquerias-y-salones",
    "venta-de-parcelas": "inmobiliarias",
}


def landing_publicada(slug_rubro):
    """(href, H1 de la landing) si existe; None si no."""
    destino = LANDINGS.get(slug_rubro)
    if not destino:
        return None
    ruta = os.path.join(RAIZ, HUB, destino, "index.html")
    if not os.path.isfile(ruta):
        return None
    m = re.search(r"<h1[^>]*>(.*?)</h1>", _leer(ruta), re.S)
    h1 = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else destino
    return "/%s/%s/" % (HUB, destino), h1


def guia_publicada(slug):
    """(href, H1 de la guia) si esta publicada; None si todavia no sale."""
    if not slug:
        return None
    ruta = os.path.join(RAIZ, "blog", slug, "index.html")
    if not os.path.isfile(ruta):
        return None
    m = re.search(r"<h1[^>]*>(.*?)</h1>", _leer(ruta), re.S)
    h1 = html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else slug
    return "/blog/%s/" % slug, h1


# Paginas que NO llevan el footer comun: el arbol de enlaces y la home vieja,
# y los stubs de redireccion (no tienen footer).
FUERA = {"links/index.html", "index-v2.html"}


def h1_caso(marca, rubro):
    return "%s: %s" % (marca, rubro)


def _a(href, texto):
    return '<a href="%s">%s</a>' % (href, html.escape(texto, quote=False))


def footer_html():
    redes = open(os.path.join(RAIZ, "_blog", "footer_redes.html"), encoding="utf-8").read().strip()
    casos = "".join(_a("/proyectos/%s/" % s, h1_caso(m, r)) for s, m, r in CASOS)
    servicios = "".join(_a("/servicios/%s/" % s, t) for s, t in SERVICIOS)
    guias = "".join(_a(h, t) for h, t in GUIAS)
    explorar = "".join(_a(h, t) for h, t in (
        ("/", "Inicio"), ("/servicios/", "Servicios"), ("/proyectos/", "Proyectos"),
        ("/blog/", "Blog"), ("/%s/" % HUB, HUB_H1), ("/paginas-web-santiago/", "Páginas web en Santiago"), ("/paginas-web-maipu/", "Páginas web en Maipú"), ("/cotizar/", "Cotizar"), ("/sobre-gogodevs/", "Nosotros"),
        ("/contacto/", "Contacto")))
    return (
        '<footer class="site-footer"><!-- footer comun: se edita en _blog/sitio_comun.py, no aca -->'
        '<div class="container site-footer__content site-footer__content--comun">'
        '<div class="site-footer__brand">'
        '<p>GoGoDevS &middot; Desarrollo Web Profesional &middot; gogodevs.cl</p>'
        '<p class="site-footer__note">Desarrollo web, ecommerce, sistemas a medida y automatización '
        'para negocios en Chile.</p>'
        '<a href="mailto:contacto@gogodevs.cl">contacto@gogodevs.cl</a>' + redes +
        '<p class="site-footer__copy">&copy; 2026 GoGoDevS.</p>'
        '<p class="site-footer__copy">GoGoDevS es la marca comercial de Diego Alfonso Dinamarca Abarca.</p>'
        '</div>'
        '<nav class="site-footer__nav" aria-label="Explorar"><span class="site-footer__nav-title">Explorar</span>'
        '<div class="site-footer__links">' + explorar + '</div></nav>'
        '<nav class="site-footer__nav" aria-label="Servicios"><span class="site-footer__nav-title">Servicios</span>'
        '<div class="site-footer__links">' + servicios + '</div></nav>'
        '<nav class="site-footer__nav" aria-label="Casos reales"><span class="site-footer__nav-title">Casos reales</span>'
        '<div class="site-footer__links site-footer__links--casos">' + casos + '</div></nav>'
        '<nav class="site-footer__nav" aria-label="Guías"><span class="site-footer__nav-title">Guías</span>'
        '<div class="site-footer__links">' + guias + '</div></nav>'
        '<div class="footer-legal">'
        '<a href="/legal/privacidad/">Privacidad</a><a href="/legal/terminos/">Términos</a>'
        '<a href="/legal/pagos-y-cancelacion/">Pagos y cancelación</a>'
        # data-gg-consentimiento: medicion.js lo intercepta y reabre el aviso.
        # Sin JS, el enlace igual lleva a la sección de cookies de la política.
        '<a href="/legal/privacidad/#cookies" data-gg-consentimiento>Preferencias de cookies</a>'
        '<a href="https://maps.google.com/?cid=9703305989011734289" target="_blank" rel="noopener">Nuestra ficha en Google</a>'
        '</div></div></footer>'
    )


FOOTER_RE = re.compile(r'<footer class="site-footer">.*?</footer>', re.S)


def paginas():
    for carpeta, dirs, archivos in os.walk(RAIZ):
        dirs[:] = [d for d in dirs if not d.startswith((".", "_"))]
        for n in archivos:
            if n.endswith(".html"):
                ruta = os.path.join(carpeta, n)
                rel = os.path.relpath(ruta, RAIZ).replace("\\", "/")
                if rel not in FUERA:
                    yield rel, ruta
    for n in ("plantilla_articulo.html", "plantilla_indice.html"):
        yield "_blog/" + n, os.path.join(RAIZ, "_blog", n)


def _leer(ruta):
    return open(ruta, encoding="utf-8", newline="").read()


def _escribir(ruta, texto):
    open(ruta, "w", encoding="utf-8", newline="").write(texto)


def aplicar():
    footer = footer_html()
    cambiadas = []
    for rel, ruta in paginas():
        t = _leer(ruta)
        if not FOOTER_RE.search(t):
            continue  # stub de redireccion
        n = FOOTER_RE.sub(lambda m: footer, t, count=0)
        n = re.sub(r"style\.css\?v=[0-9A-Za-z_-]+", "style.css?v=" + CSS_VERSION, n)
        for script, version in JS_VERSION.items():
            n = re.sub(r'/assets/js/%s(?:\?v=[0-9A-Za-z_-]+)?"' % re.escape(script),
                       '/assets/js/%s?v=%s"' % (script, version), n)
        # Un script viejo pegó los íconos de redes tras CUALQUIER mailto, también
        # dentro del texto (contacto y las tres legales). Fuera del footer sobran.
        pie = n.find('<footer class="site-footer">')
        if pie > 0:
            n = re.sub(r'<!-- redes-gogodevs --><div class="site-footer__redes">.*?</div>', '', n[:pie], flags=re.S) + n[pie:]
        m = re.match(r"proyectos/([^/]+)/index\.html$", rel)
        if m:
            caso = {s: (ma, ru) for s, ma, ru in CASOS}.get(m.group(1))
            if caso:
                marca, rubro = caso
                # El ": " va oculto a la vista: el texto del H1 queda "Marca: rubro",
                # igual al enlace del footer, y en pantalla el rubro va debajo.
                n = re.sub(r'<h1 id="page-title">.*?</h1>',
                           '<h1 id="page-title">%s<span class="caso-rubro"><span class="visually-hidden">: </span>%s</span></h1>'
                           % (html.escape(marca, quote=False), html.escape(rubro, quote=False)), n, count=1)
                # Los 6 casos con title generico ("Caso de Desarrollo Web") pasan a decir su rubro.
                n = re.sub(r"<title>([^<|]+)\| Caso de Desarrollo Web \| GoGoDevS</title>",
                           lambda mm: "<title>%s| %s | GoGoDevS</title>" % (mm.group(1), rubro[0].upper() + rubro[1:]), n)
            if m:
                n = _con_bloque_rubro(n, m.group(1))
        n = con_campana_temprana(n)
        n = con_tema_claro(n)
        if n != t:
            _escribir(ruta, n)
            cambiadas.append(rel)
    if escribir_hub():
        cambiadas.append(HUB + "/index.html")
    # ENG-12 (28-11-2026): lastmod = fecha del ultimo cambio del <main>, no del pie.
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # tambien con python -I
    import lastmod
    fechadas = lastmod.aplicar()
    print("Paginas cambiadas: %d | lastmod nuevo: %d" % (len(cambiadas), len(fechadas)))
    return cambiadas


# ---------------------------------------------------------------------------
# Campana sin salto de diseno (CLS), 30-11-2026
# ---------------------------------------------------------------------------
# Lighthouse midio CLS 0,917 en la portada: campana.js (con defer) mostraba la
# franja y la seccion de Navidad DESPUES de pintar y empujaba todo el <main>.
# La regla de seguridad sigue igual (todo nace [hidden]; sin JS o fuera de
# fecha no se ve nada): este script en linea del <head> solo marca <html> con
# la clase de la campana ANTES del primer cuadro, y style.css muestra los
# bloques con esa clase. campana.js despues rellena el contador y la apaga si
# vence con la pestana abierta. Las fechas se leen de campana.js: un solo lugar.
CAMPANA_RE = re.compile(r"<!-- campana-temprano -->.*?<!-- /campana-temprano -->", re.S)


def fechas_campana():
    js = _leer(os.path.join(RAIZ, "assets", "js", "campana.js"))
    def ventana(nombre):
        m = re.search(r'%s:\s*\{\s*inicio:\s*"([^"]+)",\s*fin:\s*"([^"]+)"' % nombre, js)
        return (m.group(1), m.group(2)) if m else None
    tema = re.search(r'tema:\s*"([^"]+)"', js)
    return ventana("decoracion"), ventana("oferta"), tema.group(1) if tema else ""


def campana_temprana_html():
    deco, oferta, tema = fechas_campana()
    if not oferta:
        return ""
    partes = ["var d=new Date(),h=document.documentElement;"]
    if deco and tema:
        partes.append('if(d>=new Date("%s")&&d<=new Date("%s"))h.classList.add("%s");' % (deco[0], deco[1], tema))
    partes.append('if(d>=new Date("%s")&&d<=new Date("%s"))h.classList.add("campana-activa");' % oferta)
    return "<!-- campana-temprano --><script>(function(){%s})();</script><!-- /campana-temprano -->" % "".join(partes)


def con_campana_temprana(texto):
    """Pone (o actualiza) el script en linea en las paginas que cargan campana.js."""
    if "campana.js" not in texto or "</head>" not in texto:
        return CAMPANA_RE.sub("", texto)
    bloque = campana_temprana_html()
    if CAMPANA_RE.search(texto):
        return CAMPANA_RE.sub(lambda m: bloque, texto, count=1)
    return texto.replace("</head>", bloque + "</head>", 1) if bloque else texto


# (?:\r?\n)? y no \n?: en Windows el repo sale con CRLF y el \n? dejaba el \r,
# asi que cada --aplicar local sumaba una linea en blanco a los 14 casos (03-11-2026).
BLOQUE_RE = re.compile(r"<!-- rubro:inicio -->.*?<!-- rubro:fin -->(?:\r?\n)?", re.S)


def _con_bloque_rubro(texto, slug_caso):
    """Al final del caso: la guia de su rubro (si ya salio) y la pagina de rubros.

    Tanda 3: los casos recibian entre 3 y 14 enlaces internos y no enlazaban a
    ninguna guia; las guias si enlazaban a los casos. Ahora es ida y vuelta.
    """
    rubro = next((r for r in RUBROS if slug_caso in r[2]), None)
    texto = BLOQUE_RE.sub("", texto)
    if not rubro or "</main>" not in texto:
        return texto
    nombre, articulo = rubro[1], rubro[3]
    enlaces = []
    landing = landing_publicada(rubro[0])
    if landing:
        enlaces.append("Servicio: " + _a(landing[0], landing[1]))
    guia = guia_publicada(articulo)
    if guia:
        enlaces.append("Guía: " + _a(guia[0], guia[1]))
    # El texto es el H1 del hub (regla de Jorge: el enlace dice el H1 de su destino).
    enlaces.append(_a("/%s/#%s" % (HUB, rubro[0]), HUB_H1))
    bloque = (
        '<!-- rubro:inicio -->'
        '<section class="section section--surface" aria-labelledby="rubro-title">'
        '<div class="container"><h2 id="rubro-title">%s</h2>'
        '<p>%s</p></div></section>'
        '<!-- rubro:fin -->\n' % (html.escape(nombre, quote=False), " · ".join(enlaces))
    )
    i = texto.rfind("</main>")
    return texto[:i] + bloque + texto[i:]


def escribir_hub():
    """Escribe /paginas-web-por-rubro/ con el esqueleto de /servicios/. True si cambio."""
    casos = {s: (m, r) for s, m, r in CASOS}
    shell = _leer(os.path.join(RAIZ, "servicios", "index.html"))
    titulo = "Páginas web por rubro: casos reales en Chile | GoGoDevS"
    # 03-11-2026: bajo 155 caracteres (tenia 165 y Google la cortaba).
    desc = ("Páginas web y tiendas online por rubro: salones de belleza, inmobiliarias, repuestos, "
            "pastelerías, transporte y más, con casos reales de GoGoDevS en Chile.")
    url = "https://www.gogodevs.cl/%s/" % HUB

    bloques, items = [], []
    for slug, nombre, slugs_casos, articulo in RUBROS:
        presentes = [c for c in slugs_casos if c in casos]
        if not presentes:
            continue
        lis = "".join("<li>%s</li>" % _a("/proyectos/%s/" % c, h1_caso(*casos[c])) for c in presentes)
        guia = guia_publicada(articulo)
        extra = "<p>Guía: %s</p>" % _a(guia[0], guia[1]) if guia else ""
        landing = landing_publicada(slug)
        if landing:
            extra = "<p>Servicio: %s</p>" % _a(landing[0], landing[1]) + extra
        bloques.append('<article class="service-card" id="%s"><h2>%s</h2><ul>%s</ul>%s</article>'
                       % (slug, html.escape(nombre, quote=False), lis, extra))
        items.append(nombre)
    main = (
        '<main id="contenido" tabindex="-1">'
        '<section class="hero section" aria-labelledby="rubro-hub-title"><div class="container">'
        '<h1 id="rubro-hub-title">%s</h1>'
        '<p>Cada rubro necesita cosas distintas: un salón necesita que le reserven, una tienda de '
        'repuestos que el cliente encuentre la pieza exacta, una inmobiliaria mostrar cada proyecto '
        'con su ubicación. Acá están los sitios que ya hicimos, ordenados por rubro, y la guía de '
        'cada uno.</p></div></section>'
        '<section class="section rubro-hub"><div class="container"><div class="services-grid">%s</div>'
        '<p>¿Tu rubro no está? %s o revisa %s.</p></div></section></main>'
        % (html.escape(HUB_H1, quote=False), "".join(bloques),
           _a("/cotizar/", "Cuéntanos tu proyecto"), _a("/servicios/", "todos los servicios"))
    )
    ld = json.dumps([
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Inicio", "item": "https://www.gogodevs.cl/"},
            {"@type": "ListItem", "position": 2, "name": HUB_H1, "item": url}]},
        {"@context": "https://schema.org", "@type": "CollectionPage", "name": HUB_H1, "url": url,
         "description": desc, "about": items},
    ], ensure_ascii=False, indent=2)

    t = shell
    t = re.sub(r"<title>.*?</title>", lambda m: "<title>%s</title>" % html.escape(titulo, quote=False), t, count=1, flags=re.S)
    for patron in (r'(<meta name="description" content=")[^"]*(")',
                   r'(<meta property="og:description" content=")[^"]*(")',
                   r'(<meta name="twitter:description" content=")[^"]*(")'):
        t = re.sub(patron, lambda m: m.group(1) + html.escape(desc) + m.group(2), t, count=1)
    for patron in (r'(<meta property="og:title" content=")[^"]*(")',
                   r'(<meta name="twitter:title" content=")[^"]*(")'):
        t = re.sub(patron, lambda m: m.group(1) + html.escape(titulo) + m.group(2), t, count=1)
    t = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), t, count=1)
    t = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: m.group(1) + url + m.group(2), t, count=1)
    # El segundo JSON-LD del esqueleto es el BreadcrumbList de /servicios/: se reemplaza.
    bloques_ld = list(re.finditer(r'<script type="application/ld\+json">.*?</script>', t, re.S))
    if len(bloques_ld) >= 2:
        b = bloques_ld[1]
        t = t[:b.start()] + '<script type="application/ld+json">\n%s\n</script>' % ld + t[b.end():]
    t = re.sub(r"<main\b.*?</main>", lambda m: main, t, count=1, flags=re.S)
    # Sin la marca de "pagina activa" del menu que trae el esqueleto de Servicios.
    t = t.replace(' aria-current="page"', "")

    ruta = os.path.join(RAIZ, HUB, "index.html")
    if os.path.isfile(ruta) and _leer(ruta) == t:
        return False
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    _escribir(ruta, t)
    _sitemap_con_hub()
    return True


def _sitemap_con_hub():
    ruta = os.path.join(RAIZ, "sitemap.xml")
    sm = _leer(ruta)
    loc = "https://www.gogodevs.cl/%s/" % HUB
    if loc in sm:
        return
    entrada = "  <url>\n    <loc>%s</loc>\n    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>\n" % loc
    _escribir(ruta, sm.replace("</urlset>", entrada + "</urlset>", 1))


def revisar():
    """Errores si alguna pagina tiene un footer distinto al comun."""
    footer = footer_html()
    errores = []
    for rel, ruta in paginas():
        t = _leer(ruta)
        encontrados = FOOTER_RE.findall(t)
        if not encontrados:
            continue
        if any(f != footer for f in encontrados):
            errores.append("%s: el footer no es el comun (se edita en _blog/sitio_comun.py y se corre --aplicar)" % rel)
        if con_tema_claro(t) != t:
            errores.append("%s: falta la hoja del tema claro o no va despues de style.css (correr --aplicar)" % rel)
    return errores


if __name__ == "__main__":
    if "--aplicar" in sys.argv:
        aplicar()
    elif "--revisar" in sys.argv:
        e = revisar()
        print("\n".join(e) or "footer comun en todas las paginas")
        sys.exit(1 if e else 0)
    else:
        print(__doc__)
