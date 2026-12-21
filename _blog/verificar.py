#!/usr/bin/env python3
"""Chequeo antes de publicar (solo biblioteca estandar). Sale con codigo 1 si
algo esta mal, asi el workflow NO despliega un sitio roto.

Revisa:
  - todos los JSON-LD de las paginas que se suben parsean con json.loads
  - 0 enlaces internos rotos (href/src que empiezan con "/")
  - articulos del blog: title <= 60, description <= 155, un solo <h1>,
    canonical correcto, foto de portada presente
  - borradores: slugs unicos, 900-1500 palabras, sin voseo, sin "Cyber",
    sin *.onrender.com, y sin enlaces a articulos que se publican despues
  - NADA futuro en lo que se sube: ni HTML, ni foto, ni sitemap, ni indice
  - los workflows de deploy excluyen _blog/, _programados/ y _tree/
  - cada Tree de /t/ coincide con su JSON de _tree/negocios/ (noindex, fuera del sitemap)

Uso: python _blog/verificar.py [--hoy AAAA-MM-DD] [--raiz RUTA]
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import publicar  # noqa: E402

EXCLUIR = {".git", ".github", "_blog", "_programados", "_tree", "whatsapp-agentkit", "node_modules", ".vscode"}
VOSEO = re.compile(r"\b(vos|fijate|acordate|mirá|andá|vení|dale|che)\b", re.I)
VOSEO_TILDE = re.compile(r"\b\w+(?:ás|és|ís)\b")
VOSEO_OK = {"más", "después", "además", "jamás", "atrás", "detrás", "demás", "través", "inglés", "interés",
            "francés", "portugués", "japonés", "país", "maíz", "anís", "mes", "vez", "ves", "das", "das",
            "estás", "están", "está", "tendrás", "podrás", "verás", "sabrás", "harás", "dirás", "querrás",
            "vendrás", "estés", "des", "veces", "cortés", "revés", "ciprés", "marqués", "parís", "estrés",
            "ciempiés", "quizás", "compás", "jamás", "mamás", "papás", "sofás", "ajís", "rubís", "esquís",
            "cafés", "bebés", "tés", "pies", "cuchuflís"}


# Dominio propio de cada caso de /proyectos/ (comprobado en vivo el 04-11-2026).
CASOS_SITIO = {
    "dulcecita": "dulcecita.cl",
    "fco-climatizacion": "fcoclimatizacion.cl",
    "max-services-spa": "maxservicesspa.cl",
    "medina4x4": "medina4x4.cl",
    "mida": "mida.cl",
    "popi": "popiuniformes.cl",
    "puas-tatuajes": "puastatuajes.cl",
    "punto-parcelas": "puntoparcelas.cl",
    "ruta-motors": "rutamotors.cl",
    "saferoom": "saferoom.cl",
    "salon-amanda": "salonamanda.cl",
    "sindicato-aza": "sindicatoaza.cl",
    "travesia-logistica": "travesialogistica.cl",
    "voa-chile": "voachile.cl",
}
# Sin dominio propio: Villarreal solo tiene el subdominio de Render (prohibido
# enlazarlo) y La Dolce Mammina no tiene sitio publicado.
SIN_SITIO_PROPIO = {"villarreal", "la-dolce-mammina"}
# Sitio del cliente CAIDO: el caso se queda en /proyectos/, pero sin el boton
# "Visitar" que lleva a un error. 07-12-2026: saferoom.cl responde 503 desde
# que Render suspendio el servicio el 01-12. Cuando vuelva, sacarlo de aca y
# reponer el boton en proyectos/saferoom/index.html.
SITIO_SUSPENDIDO = {"saferoom"}


def texto_visible(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t)


def archivos_publicables(raiz):
    for dirpath, dirnames, filenames in os.walk(raiz):
        dirnames[:] = [d for d in dirnames if d not in EXCLUIR]
        for f in filenames:
            if f.endswith(".html"):
                yield os.path.join(dirpath, f)


def existe_interno(raiz, href):
    ruta = re.split(r"[?#]", href)[0]
    if not ruta or ruta == "/":
        return True
    p = os.path.join(raiz, ruta.lstrip("/").replace("/", os.sep))
    if ruta.endswith("/"):
        return os.path.isfile(os.path.join(p, "index.html"))
    return os.path.isfile(p) or os.path.isfile(os.path.join(p, "index.html"))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser()
    ap.add_argument("--hoy")
    ap.add_argument("--raiz", default=publicar.RAIZ_DEF)
    args = ap.parse_args()
    raiz = os.path.abspath(args.raiz)
    hoy = dt.date.fromisoformat(args.hoy) if args.hoy else publicar.hoy_en_chile()
    errores = []
    avisos = []

    # 1-2. JSON-LD y enlaces internos en todo lo que se sube
    n_html = n_ld = n_links = 0
    for ruta in archivos_publicables(raiz):
        n_html += 1
        rel = os.path.relpath(ruta, raiz)
        t = open(ruta, encoding="utf-8", errors="replace").read()
        for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            n_ld += 1
            try:
                json.loads(bloque)
            except Exception as e:
                errores.append("JSON-LD invalido en %s: %s" % (rel, e))
        for href in re.findall(r'(?:href|src)="(/[^"/][^"]*|/)"', t):
            n_links += 1
            if not existe_interno(raiz, href):
                errores.append("Enlace interno roto en %s -> %s" % (rel, href))
        # 03-11-2026: la home enlazaba a villarreal.onrender.com (el subdominio
        # de Render, no el sitio del cliente). Un caso se enlaza a su pagina en
        # /proyectos/ o al dominio propio del cliente, nunca a onrender.com.
        if re.search(r'href="https?://[^"]*\.onrender\.com', t):
            errores.append("%s enlaza a un *.onrender.com (usar /proyectos/<caso>/ o el dominio del cliente)" % rel)
        # 04-11-2026: Google pide que cada pregunta del FAQPage este visible en
        # la pagina; declarar una que no se ve es marcado engañoso.
        visible = None
        for bloque in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
            try:
                datos = json.loads(bloque)
            except Exception:
                continue  # ya quedo reportado arriba
            for item in (datos if isinstance(datos, list) else datos.get("@graph", [datos])):
                if not isinstance(item, dict) or item.get("@type") != "FAQPage":
                    continue
                if visible is None:
                    visible = texto_visible(t)
                for q in item.get("mainEntity", []):
                    pregunta = re.sub(r"\s+", " ", html.unescape(q.get("name", ""))).strip()
                    if pregunta not in visible:
                        errores.append("%s: el FAQPage declara una pregunta que no se ve: %s" % (rel, pregunta))

    # 2b. 04-11-2026: mas de la mitad de las impresiones de gogodevs.cl son gente
    # buscando AL CLIENTE ("medina 4x4": 336 en 3 meses) que cae en su caso. Si
    # el caso no enlaza al sitio del cliente, esa persona no tiene como llegar.
    # Un caso nuevo obliga a decidir: va en CASOS_SITIO o en SIN_SITIO_PROPIO.
    carpeta_casos = os.path.join(raiz, "proyectos")
    for caso in sorted(os.listdir(carpeta_casos)):
        ruta = os.path.join(carpeta_casos, caso, "index.html")
        if not os.path.isfile(ruta):
            continue
        if caso in SIN_SITIO_PROPIO:
            continue
        dominio = CASOS_SITIO.get(caso)
        if caso in SITIO_SUSPENDIDO:
            t = open(ruta, encoding="utf-8", errors="replace").read()
            if dominio and re.search(r'href="https?://(www\.)?%s' % re.escape(dominio), t):
                errores.append("/proyectos/%s/: enlaza a %s, que esta caido (SITIO_SUSPENDIDO)" % (caso, dominio))
            continue
        if not dominio:
            errores.append("/proyectos/%s/: agregarlo a CASOS_SITIO (su dominio) o a SIN_SITIO_PROPIO en verificar.py" % caso)
            continue
        t = open(ruta, encoding="utf-8", errors="replace").read()
        if not re.search(r'<a [^>]*href="https://(www\.)?%s/?"' % re.escape(dominio), t):
            errores.append("/proyectos/%s/: no enlaza al sitio del cliente (https://%s/)" % (caso, dominio))

    # 3. Borradores
    borradores = publicar.cargar_borradores(raiz)  # ya falla si hay slugs repetidos
    fechas = {b["slug"]: b["fecha"] for b in borradores}
    for b in borradores:
        nombre = b["archivo"]
        palabras = publicar.contar_palabras(b)
        if not 900 <= palabras <= 1500:
            errores.append("%s: %d palabras (debe ser 900-1500)" % (nombre, palabras))
        if len(b["titulo"]) > 60:
            errores.append("%s: title de %d caracteres" % (nombre, len(b["titulo"])))
        if len(b["descripcion"]) > 155:
            errores.append("%s: description de %d caracteres" % (nombre, len(b["descripcion"])))
        texto = publicar.texto_plano(b["cuerpo"]) + " " + " ".join(q + " " + a for q, a in b["faq"])
        texto += " " + b["titulo"] + " " + b["h1"] + " " + b["descripcion"]
        for m in VOSEO.finditer(texto):
            errores.append("%s: posible voseo '%s'" % (nombre, m.group(0)))
        for m in VOSEO_TILDE.finditer(texto):
            if m.group(0).lower() not in VOSEO_OK:
                errores.append("%s: revisar palabra '%s' (voseo?)" % (nombre, m.group(0)))
        if re.search(r"cyber", texto + b["cuerpo"], re.I):
            errores.append("%s: menciona Cyber" % nombre)
        if "onrender.com" in b["cuerpo"]:
            errores.append("%s: enlaza a onrender.com" % nombre)
        if "<h1" in b["cuerpo"]:
            errores.append("%s: el cuerpo trae un <h1> propio" % nombre)
        for href in re.findall(r'href="([^"]+)"', b["cuerpo"]):
            if href.startswith("http"):
                errores.append("%s: enlace externo en el cuerpo (%s), revisar" % (nombre, href))
                continue
            m = re.match(r"^/blog/([^/]+)/", href)
            if m and m.group(1) in fechas and fechas[m.group(1)] > b["fecha"]:
                errores.append("%s: enlaza a un articulo que se publica despues (%s)" % (nombre, href))
            elif not (m and m.group(1) in fechas) and not existe_interno(raiz, href):
                errores.append("%s: enlace interno roto %s" % (nombre, href))
        if not os.path.isfile(publicar.ruta_foto_fuente(raiz, b["slug"])):
            # Aviso, no error: el publicador ya se salta ese articulo y el resto
            # del dia tiene que poder desplegarse igual.
            avisos.append("%s: falta la foto %s.webp (no se publica hasta que exista)" % (nombre, b["slug"]))

    # 3b. Footer comun en todas las paginas (14-10-2026): llego a haber 31
    # versiones copiadas a mano en 40 paginas. Se edita en sitio_comun.py.
    import sitio_comun
    errores.extend(sitio_comun.revisar())

    # 3b'. lastmod real (ENG-12, 28-11-2026): si el <main> de una pagina cambio,
    # su lastmod tiene que moverse. Lo actualiza sitio_comun.py --aplicar.
    import lastmod
    errores.extend(lastmod.revisar())

    # 3c. GoGoDevS Tree sin web (11-11-2026): cada /t/<negocio>/ sale de su JSON
    # en _tree/negocios/ y nadie lo edita a mano; van con noindex y fuera del
    # sitemap. Si alguien toca t/ directo o se olvida de regenerar, no se sube.
    sys.path.insert(0, os.path.join(raiz, "_tree"))
    import generar as tree_generar
    errores.extend(tree_generar.revisar())

    # 4. Nada futuro en lo que se sube
    sitemap = open(os.path.join(raiz, "sitemap.xml"), encoding="utf-8").read()
    indice = open(os.path.join(raiz, "blog", "index.html"), encoding="utf-8").read()
    publicados = 0
    for b in borradores:
        html_pub = os.path.join(raiz, "blog", b["slug"], "index.html")
        foto_pub = publicar.ruta_foto_publicada(raiz, b["slug"])
        if b["fecha"] > hoy:
            for cosa, presente in (("HTML", os.path.exists(html_pub)), ("foto", os.path.exists(foto_pub)),
                                   ("sitemap", "/blog/%s/" % b["slug"] in sitemap),
                                   ("indice", "/blog/%s/" % b["slug"] in indice)):
                if presente:
                    errores.append("FUTURO %s (%s) presente en %s" % (b["slug"], b["fecha"], cosa))
        elif os.path.exists(html_pub):
            publicados += 1
            if not os.path.exists(foto_pub):
                errores.append("%s publicado SIN su foto" % b["slug"])

    # 5. Articulos publicados
    for slug in sorted(os.listdir(os.path.join(raiz, "blog"))):
        ruta = os.path.join(raiz, "blog", slug, "index.html")
        if not os.path.isfile(ruta):
            continue
        t = open(ruta, encoding="utf-8").read()
        title = re.search(r"<title>(.*?)</title>", t, re.S).group(1)
        desc = re.search(r'<meta name="description" content="([^"]*)"', t).group(1)
        import html as _h
        if len(_h.unescape(title)) > 60:
            errores.append("/blog/%s/: title de %d caracteres" % (slug, len(_h.unescape(title))))
        if len(_h.unescape(desc)) > 155:
            errores.append("/blog/%s/: description de %d caracteres" % (slug, len(_h.unescape(desc))))
        if len(re.findall(r"<h1[\s>]", t)) != 1:
            errores.append("/blog/%s/: no tiene exactamente un <h1>" % slug)
        if '<link rel="canonical" href="https://www.gogodevs.cl/blog/%s/">' % slug not in t:
            errores.append("/blog/%s/: canonical incorrecto" % slug)
        if "onrender.com" in t:
            errores.append("/blog/%s/: contiene onrender.com" % slug)

    # 6. Los deploys excluyen las carpetas privadas y van por FTPS verificado (nunca FTP en claro).
    #    El mirror puede estar en el workflow o en el script comun que el workflow llama.
    script_ftp = os.path.join(raiz, ".github", "scripts", "desplegar_ftp.sh")
    for wf in ("deploy.yml", "blog-diario.yml"):
        ruta = os.path.join(raiz, ".github", "workflows", wf)
        if not os.path.exists(ruta):
            errores.append("falta .github/workflows/%s" % wf)
            continue
        t = open(ruta, encoding="utf-8").read()
        t_mirror = t
        if "desplegar_ftp.sh" in t:
            if not os.path.exists(script_ftp):
                errores.append("%s llama a desplegar_ftp.sh y el script no existe" % wf)
                continue
            t_mirror = open(script_ftp, encoding="utf-8").read()
            for ajuste in ("ftp:ssl-force yes", "ftp:ssl-protect-data yes", "ssl:verify-certificate yes", "ssl:check-hostname yes"):
                if ajuste not in t_mirror:
                    errores.append("desplegar_ftp.sh no tiene '%s' (el FTP podria ir sin TLS o sin verificar)" % ajuste)
            # mirror --delete solo con la raiz comprobada: centinela exigido y excluido del mirror
            if 'CENTINELA=".gogodevs-publicacion"' not in t_mirror or "--exclude ^\\\\.gogodevs-publicacion" not in t_mirror:
                errores.append("desplegar_ftp.sh no comprueba o no protege el centinela .gogodevs-publicacion")
            # el glob .git* de lftp no excluye directorios: .git/ y .github/ van como regex (16-11-2026)
            for oculta in (".git", ".github"):
                if "--exclude ^\\\\%s/" % oculta not in t_mirror:
                    errores.append("desplegar_ftp.sh sube la carpeta %s/ al hosting" % oculta)
        for carpeta in ("_blog", "_programados", "_tree"):
            if "--exclude ^%s/" % carpeta not in t_mirror:
                errores.append("%s no excluye %s/ del FTP" % (wf, carpeta))
        if "ftp:ssl-allow no" in t or "ftp:ssl-allow no" in t_mirror:
            errores.append("%s despliega por FTP sin cifrar (ftp:ssl-allow no)" % wf)

    # 7. Nada interno se sube a public_html (13-11-2026). herramientas/refrescar_resenas.py
    #    se podia descargar desde el sitio. Se calcula lo que subiria el mirror (todo el repo
    #    menos las exclusiones REALES de desplegar_ftp.sh) y se rechazan scripts, datos y
    #    respaldos. Si alguien saca una exclusion (p. ej. ^_blog/), esto falla.
    if os.path.exists(script_ftp):
        import fnmatch
        texto_ftp = open(script_ftp, encoding="utf-8").read()
        linea_mirror = next((l for l in texto_ftp.splitlines() if l.strip().startswith("mirror ")), "")
        if not linea_mirror:
            errores.append("desplegar_ftp.sh no tiene la linea mirror: no se puede revisar que sube")
        else:
            excl_re = [re.compile(p.replace("\\\\", "\\").replace("\\$", "$"))
                       for p in re.findall(r"--exclude\s+(\S+)", linea_mirror)]
            excl_glob = re.findall(r"--exclude-glob\s+(\S+)", linea_mirror)
            internos = (".py", ".pyc", ".sh", ".ps1", ".bat", ".env", ".sql", ".bak", ".log", ".pem", ".key")
            carpetas_internas = ("herramientas", "__pycache__", "node_modules")
            for base, dirs, archivos in os.walk(raiz):
                dirs[:] = [d for d in dirs if d != ".git"]
                for nombre in archivos:
                    rel = os.path.relpath(os.path.join(base, nombre), raiz).replace(os.sep, "/")
                    partes = rel.split("/")
                    if any(r.search(rel) for r in excl_re):
                        continue
                    if any(fnmatch.fnmatch(p.rstrip("/"), g.rstrip("/")) for p in partes for g in excl_glob):
                        continue
                    if rel.lower().endswith(internos) or any(c in partes[:-1] for c in carpetas_internas):
                        errores.append("el deploy subiria un archivo interno a public_html: %s" % rel)

    print("Hoy: %s | HTML revisados: %d | JSON-LD: %d | enlaces internos: %d | borradores: %d | publicados: %d"
          % (hoy, n_html, n_ld, n_links, len(borradores), publicados))
    for a in avisos:
        print("  ! " + a)
    if errores:
        print("ERRORES (%d):" % len(errores))
        for e in errores:
            print("  x " + e)
        return 1
    print("OK: sin errores")
    return 0


if __name__ == "__main__":
    sys.exit(main())
