# -*- coding: utf-8 -*-
"""lastmod real en el sitemap (ENG-12, 28-11-2026).

POR QUE EXISTE
  26 de las 74 URLs del sitemap decian 2026-10-07 aunque su contenido cambio
  despues (/servicios/desarrollo-web/ cambio title y H1 el 03-11). Un lastmod
  que no se mueve le dice a Google que no hay nada nuevo que leer: la revision
  del 26-11 encontro esa pagina sin rastrear desde el 18-10.

QUE HACE
  Por cada URL del sitemap guarda una huella del <main> de su HTML. Si la
  huella cambia, el lastmod pasa a ser hoy; si no, queda la fecha guardada. El
  pie comun, el CSS o los scripts no cuentan: solo el contenido principal.

  EL BLOG (desde el 15-12-2026): antes quedaba fuera porque publicar.py le pone
  la fecha del articulo o su `modificado:`. Pero editar un articulo sin tocar
  `modificado:` no movia nada: el de mantencion cambio su title el 23-11 y el
  sitemap siguio diciendo 2026-11-10; Google no lo volvio a rastrear desde el
  20-11 (ronda SEO del 15-12). Ahora el blog tambien se fecha por su <main>, y
  como publicar.py sigue escribiendo su fecha en cada corrida, en el blog vale
  la MAS NUEVA de las dos: ninguna de las dos lo hace retroceder. La carga
  inicial del blog salio del historial de git, igual que la del 28-11.

  El estado vive en _blog/lastmod_main.json (URL -> huella y fecha). La primera
  carga (28-11) salio del historial de git: la fecha del ultimo commit que
  cambio el <main> de cada pagina.

    python _blog/sitio_comun.py --aplicar   actualiza lastmod y el estado (lo llama aplicar())
    verificar.py                             falla si una pagina cambio y no se corrio --aplicar
"""
import datetime as dt
import hashlib
import json
import os
import re

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITIO = "https://www.gogodevs.cl"
ESTADO = os.path.join(RAIZ, "_blog", "lastmod_main.json")
SITEMAP = os.path.join(RAIZ, "sitemap.xml")
URL_RE = re.compile(r"<url>(.*?)</url>", re.S)
LOC_RE = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")
LASTMOD_RE = re.compile(r"<lastmod>[^<]*</lastmod>")
LASTMOD_VAL_RE = re.compile(r"<lastmod>([^<]*)</lastmod>")
MAIN_RE = re.compile(r"<main\b.*?</main>", re.S)


def _leer(ruta):
    with open(ruta, encoding="utf-8", newline="") as f:
        return f.read()


def hoy_chile():
    # Hora de Chile sin depender de tzdata (no esta en Windows ni hace falta en el runner):
    # en noviembre-marzo es UTC-3; en invierno la fecha puede salir 1 h antes, da igual para un lastmod.
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=-3))).date()


def huella_main(texto):
    """Huella del contenido principal. El formato no cuenta: CRLF o LF, sangrías y
    saltos entre etiquetas dan la misma huella; un cambio de texto, no."""
    m = MAIN_RE.search(texto)
    cuerpo = re.sub(r">\s+<", "><", m.group(0) if m else texto)
    cuerpo = re.sub(r"\s+", " ", cuerpo).strip()
    return hashlib.sha256(cuerpo.encode("utf-8")).hexdigest()[:16]


def gestionada(loc):
    """Todas las URLs del sitio, el blog incluido (15-12-2026)."""
    return loc.startswith(SITIO + "/")


def es_blog(loc):
    """El blog tiene un segundo dueno del lastmod: publicar.py, que escribe la fecha
    del articulo o su `modificado:`. Ahi gana la fecha mas nueva de las dos."""
    return loc.startswith(SITIO + "/blog/")


def _fecha_en(bloque):
    m = LASTMOD_VAL_RE.search(bloque)
    return m.group(1).strip() if m else ""


def ruta_de(loc, raiz=RAIZ):
    rel = loc[len(SITIO):].lstrip("/")
    if rel == "" or rel.endswith("/"):
        return os.path.join(raiz, rel, "index.html")
    return os.path.join(raiz, rel)


def calcular(sitemap, estado, hoy, leer_main):
    """Pura. leer_main(loc) -> HTML o None si no hay archivo.

    Devuelve (sitemap_nuevo, estado_nuevo, urls_con_fecha_nueva).
    """
    nuevo_estado = dict(estado)
    cambiadas = []

    def por_url(m):
        bloque = m.group(1)
        loc_m = LOC_RE.search(bloque)
        if not loc_m or not gestionada(loc_m.group(1)):
            return m.group(0)
        loc = loc_m.group(1)
        html = leer_main(loc)
        if html is None:
            return m.group(0)
        h = huella_main(html)
        previo = estado.get(loc)
        if previo and previo.get("huella") == h:
            fecha = previo["fecha"]
        else:
            fecha = hoy.isoformat()
            nuevo_estado[loc] = {"huella": h, "fecha": fecha}
            cambiadas.append(loc)
        if es_blog(loc) and _fecha_en(bloque) > fecha:
            fecha = _fecha_en(bloque)  # el `modificado:` de publicar.py es mas nuevo
        if LASTMOD_RE.search(bloque):
            bloque = LASTMOD_RE.sub("<lastmod>%s</lastmod>" % fecha, bloque, count=1)
        else:
            nl = "\r\n" if "\r\n" in bloque else "\n"
            bloque = bloque.replace(loc_m.group(0), loc_m.group(0) + nl + "    <lastmod>%s</lastmod>" % fecha, 1)
        return "<url>" + bloque + "</url>"

    return URL_RE.sub(por_url, sitemap), nuevo_estado, cambiadas


def _leer_main_disco(loc):
    ruta = ruta_de(loc)
    return _leer(ruta) if os.path.isfile(ruta) else None


def cargar_estado():
    if not os.path.isfile(ESTADO):
        return {}
    with open(ESTADO, encoding="utf-8") as f:
        return json.load(f)


def guardar_estado(estado):
    with open(ESTADO, "w", encoding="utf-8", newline="\n") as f:
        json.dump(estado, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def aplicar(hoy=None):
    estado = cargar_estado()
    sm = _leer(SITEMAP)
    nuevo, nuevo_estado, cambiadas = calcular(sm, estado, hoy or hoy_chile(), _leer_main_disco)
    if nuevo != sm:
        with open(SITEMAP, "w", encoding="utf-8", newline="") as f:
            f.write(nuevo)
    if nuevo_estado != estado:
        guardar_estado(nuevo_estado)
    return cambiadas


def revisar():
    """Errores si el sitemap no refleja el <main> actual de alguna pagina."""
    estado = cargar_estado()
    sm = _leer(SITEMAP)
    errores = []
    for m in URL_RE.finditer(sm):
        loc_m = LOC_RE.search(m.group(1))
        if not loc_m or not gestionada(loc_m.group(1)):
            continue
        loc = loc_m.group(1)
        html = _leer_main_disco(loc)
        if html is None:
            continue
        previo = estado.get(loc)
        lm = _fecha_en(m.group(1))
        if not previo or previo.get("huella") != huella_main(html):
            errores.append("%s: su <main> cambio y el lastmod no (corre python _blog/sitio_comun.py --aplicar)" % loc)
        elif es_blog(loc) and lm < previo["fecha"]:
            errores.append("%s: lastmod %s anterior al ultimo cambio del <main> %s (corre --aplicar)" % (loc, lm or "-", previo["fecha"]))
        elif not es_blog(loc) and lm != previo["fecha"]:
            errores.append("%s: lastmod %s distinto del estado %s (corre --aplicar)" % (loc, lm or "-", previo["fecha"]))
    return errores
