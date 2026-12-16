/* Mostrador · la carta en el celular del cliente.
 *
 * Todo esto es una mejora: sin JavaScript la carta sigue funcionando (los
 * formularios agregan y llaman al garzón con un POST normal, y la hoja de la
 * mesa es un popover nativo). Con JavaScript los mismos formularios se mandan
 * por fetch pidiendo JSON, y la página no se recarga.
 *
 * La demo estática (exportar_carta) define window.MostradorDemo antes de este
 * archivo para contestar en vez del servidor: agregar, llamar, abrirPedido y
 * alListo. Los montos que se muestran salen siempre de la base o de la demo,
 * nunca se calculan aquí con un precio del HTML (G-01), salvo el subtotal de
 * la hoja antes de agregar, que es precio por cantidad del mismo plato.
 */
(() => {
  "use strict";

  const $ = (selector, raiz = document) => raiz.querySelector(selector);
  const $$ = (selector, raiz = document) => Array.from(raiz.querySelectorAll(selector));
  const leerJSON = (id) => {
    const nodo = document.getElementById(id);
    try { return nodo ? JSON.parse(nodo.textContent) : null; } catch (e) { return null; }
  };

  const T = leerJSON("textos-carta") || {};
  const platos = new Map((leerJSON("datos-platos") || []).map((p) => [String(p.id), p]));
  const demo = window.MostradorDemo || null;
  const quietos = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const VISOR_3D = "https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js";

  const rellenar = (texto, datos) => String(texto || "").replace(/\{(\w+)\}/g, (_, clave) => (clave in datos ? datos[clave] : ""));
  const pesos = (valor) => "$" + String(Math.round(Number(valor) || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  const normalizar = (texto) => String(texto || "").normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  function icono(nombre) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "icono");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    const uso = document.createElementNS("http://www.w3.org/2000/svg", "use");
    uso.setAttribute("href", "#i-" + nombre);
    svg.appendChild(uso);
    return svg;
  }

  function vibrar() {
    if (!quietos() && navigator.vibrate) navigator.vibrate(12);
  }

  /* ---------- aviso flotante ---------- */

  const aviso = $("[data-aviso]");
  let relojAviso = 0;
  function avisar(texto, nombreIcono = "listo-circulo") {
    if (!aviso || !texto) return;
    aviso.replaceChildren(icono(nombreIcono), document.createTextNode(texto));
    aviso.classList.add("visible");
    clearTimeout(relojAviso);
    relojAviso = setTimeout(() => aviso.classList.remove("visible"), 2800);
  }

  // Los mensajes del servidor (después de un POST sin JavaScript) se van solos.
  $$(".avisos-servidor").forEach((caja) => setTimeout(() => { caja.hidden = true; }, 4500));

  /* ---------- pedido (barra de abajo) ---------- */

  const irPedido = $("[data-ir-pedido]");
  function actualizarPedido(unidades, totalTexto) {
    if (!irPedido) return;
    const cuenta = $("[data-unidades]", irPedido);
    cuenta.textContent = unidades;
    $("[data-total]", irPedido).textContent = totalTexto;
    irPedido.toggleAttribute("data-vacio", !unidades);
    irPedido.setAttribute("aria-label", rellenar(T.unidades, { n: unidades }) + ", " + totalTexto);
    if (!quietos()) {
      cuenta.classList.remove("salta");
      void cuenta.offsetWidth;
      cuenta.classList.add("salta");
    }
  }
  if (irPedido && demo && demo.abrirPedido) {
    irPedido.addEventListener("click", (evento) => { evento.preventDefault(); demo.abrirPedido(); });
  }

  function marcarAgotado(id) {
    const plato = platos.get(String(id));
    if (plato) plato.agotado = true;
    $$(`[data-plato="${id}"]`).forEach((nodo) => {
      nodo.classList.add("agotado");
      const form = $("form[data-agregar]", nodo);
      if (form) form.remove();
    });
  }

  async function agregar(id, cantidad) {
    const plato = platos.get(String(id));
    const form = $(`form[data-agregar="${id}"]`);
    if (!plato || !form) return false;
    let respuesta;
    if (demo && demo.agregar) {
      respuesta = await demo.agregar(plato, cantidad);
    } else {
      const datos = new FormData(form);
      datos.set("cantidad", String(cantidad));
      let r;
      try {
        r = await fetch(form.action, {
          method: "POST", body: datos, credentials: "same-origin",
          headers: { Accept: "application/json" },
        });
      } catch (e) {
        avisar(T.error_red, "cerrar");
        return false;
      }
      respuesta = await r.json().catch(() => null);
      if (!respuesta) { avisar(T.error_red, "cerrar"); return false; }
      if (r.status === 409) marcarAgotado(id);
    }
    if (!respuesta.ok) {
      avisar(respuesta.mensaje || rellenar(T.agotado_msg, { nombre: plato.nombre }), "cerrar");
      return false;
    }
    actualizarPedido(respuesta.unidades, respuesta.total_texto);
    avisar(respuesta.mensaje || rellenar(T.agregado, { nombre: plato.nombre }));
    vibrar();
    return true;
  }

  // El "+" de cada plato: el mismo formulario, sin recargar.
  document.addEventListener("submit", async (evento) => {
    const form = evento.target.closest("form[data-agregar]");
    if (!form) return;
    evento.preventDefault();
    const boton = $("button", form);
    if (boton.disabled) return;
    boton.disabled = true;
    const ok = await agregar(form.dataset.agregar, 1);
    boton.disabled = false;
    if (ok) {
      boton.classList.add("sumado");
      setTimeout(() => boton.classList.remove("sumado"), 900);
    }
  });

  /* ---------- hojas: cierre con animación ---------- */

  function cerrarHoja(hoja) {
    if (!hoja) return;
    const abierta = hoja.matches("dialog") ? hoja.open : hoja.matches(":popover-open");
    if (!abierta) return;
    const terminar = () => {
      hoja.classList.remove("cerrando");
      if (hoja.matches("dialog")) hoja.close(); else hoja.hidePopover();
    };
    if (quietos()) return terminar();
    hoja.classList.add("cerrando");
    hoja.addEventListener("animationend", terminar, { once: true });
    setTimeout(() => { if (hoja.classList.contains("cerrando")) terminar(); }, 400);
  }

  /* ---------- hoja del plato ---------- */

  const hoja = $("[data-hoja-plato]");
  const visor = hoja && $("[data-visor]", hoja);
  let actual = null;
  let cantidad = 1;
  let cargaVisor = null;

  function cargarVisor() {
    if (window.customElements && customElements.get("model-viewer")) return Promise.resolve();
    if (!cargaVisor) {
      cargaVisor = new Promise((ok, falla) => {
        const script = document.createElement("script");
        script.type = "module";
        script.src = VISOR_3D;
        script.onload = ok;
        script.onerror = () => { cargaVisor = null; falla(new Error("visor")); };
        document.head.appendChild(script);
      }).then(() => customElements.whenDefined("model-viewer"));
    }
    return cargaVisor;
  }

  function montarVisor(plato) {
    if (visor.dataset.modelo === plato.modelo && visor.firstChild) return;
    visor.dataset.modelo = plato.modelo;
    visor.replaceChildren();
    visor.classList.add("cargando");
    const modelo = document.createElement("model-viewer");
    const atributos = {
      src: plato.modelo, alt: plato.nombre, "camera-controls": "", "touch-action": "pan-y",
      "shadow-intensity": "1", exposure: "1.05", "interaction-prompt": "none",
      ar: "", "ar-modes": "webxr scene-viewer quick-look", "ar-scale": "fixed",
    };
    if (!quietos()) { atributos["auto-rotate"] = ""; atributos["rotation-per-second"] = "18deg"; }
    Object.entries(atributos).forEach(([clave, valor]) => modelo.setAttribute(clave, valor));
    const botonAr = document.createElement("button");
    botonAr.type = "button";
    botonAr.slot = "ar-button";
    botonAr.className = "boton-ar";
    botonAr.append(icono("mesa"), document.createTextNode(T.en_tu_mesa || "AR"));
    modelo.appendChild(botonAr);
    modelo.addEventListener("load", () => visor.classList.remove("cargando"), { once: true });
    modelo.addEventListener("error", () => {
      visor.classList.remove("cargando");
      visor.replaceChildren(document.createTextNode(T.error_red));
    }, { once: true });
    visor.appendChild(modelo);
    cargarVisor().catch(() => {
      visor.classList.remove("cargando");
      visor.dataset.modelo = "";
      visor.replaceChildren(document.createTextNode(T.error_red));
    });
  }

  function mostrarVista(vista) {
    const plato = actual;
    const en3d = vista === "3d" && !!plato.modelo;
    $("[data-foto]", hoja).hidden = en3d || !plato.foto;
    $("[data-vacia]", hoja).hidden = en3d || !!plato.foto;
    visor.hidden = !en3d;
    $("[data-ayuda-3d]", hoja).hidden = !en3d;
    $$("[data-vista]", hoja).forEach((boton) => boton.setAttribute("aria-pressed", String(boton.dataset.vista === (en3d ? "3d" : "foto"))));
    if (en3d) montarVisor(plato);
  }

  function pintarPie() {
    const pie = $("[data-pie]", hoja);
    if (!pie || !actual) return;
    const puede = !actual.agotado && !!$(`form[data-agregar="${actual.id}"]`);
    const boton = $("[data-agregar-hoja]", pie);
    $(".contador", pie).hidden = !puede;
    boton.disabled = !puede;
    $("[data-agregar-texto]", boton).textContent = puede ? T.agregar : T.agotado;
    $("[data-monto]", boton).textContent = puede ? pesos(actual.precio * cantidad) : "";
    $("[data-cantidad]", pie).textContent = cantidad;
    $("[data-menos]", pie).disabled = cantidad <= 1;
    $("[data-mas]", pie).disabled = cantidad >= 20;
  }

  function abrirPlato(id, vista) {
    const plato = platos.get(String(id));
    if (!hoja || !plato) return;
    actual = plato;
    cantidad = 1;
    $("[data-nombre]", hoja).textContent = plato.nombre;
    $("[data-precio]", hoja).textContent = plato.agotado ? T.agotado : plato.precio_texto;
    const descripcion = $("[data-descripcion]", hoja);
    descripcion.textContent = plato.descripcion || "";
    descripcion.hidden = !plato.descripcion;
    const lista = $("[data-etiquetas-hoja]", hoja);
    lista.replaceChildren(...(plato.etiquetas || []).map(([clave, nombre]) => {
      const li = document.createElement("li");
      li.append(icono(clave), document.createTextNode(nombre));
      return li;
    }));
    lista.hidden = !lista.children.length;
    const foto = $("[data-foto]", hoja);
    if (plato.foto) { foto.src = plato.foto; foto.alt = plato.nombre; } else { foto.removeAttribute("src"); }
    $("[data-vacia]", hoja).textContent = (plato.nombre || "").slice(0, 1);
    $("[data-cambio]", hoja).hidden = !(plato.modelo && plato.foto);
    mostrarVista(vista === "3d" || !plato.foto ? "3d" : "foto");
    pintarPie();
    if (!hoja.open) hoja.showModal();
    hoja.scrollTop = 0;
  }

  if (hoja) {
    document.addEventListener("click", (evento) => {
      const abridor = evento.target.closest("[data-abrir]");
      if (!abridor) return;
      const pide3d = !!evento.target.closest(".chip-3d, .sello-3d");
      abrirPlato(abridor.dataset.abrir, pide3d ? "3d" : "foto");
    });
    $$("[data-vista]", hoja).forEach((boton) => boton.addEventListener("click", () => mostrarVista(boton.dataset.vista)));
    $("[data-cerrar]", hoja).addEventListener("click", () => cerrarHoja(hoja));
    // Tocar fuera de la hoja (en el velo) la cierra.
    hoja.addEventListener("click", (evento) => {
      if (evento.target !== hoja) return;
      const caja = hoja.getBoundingClientRect();
      const fuera = evento.clientY < caja.top || evento.clientY > caja.bottom || evento.clientX < caja.left || evento.clientX > caja.right;
      if (fuera) cerrarHoja(hoja);
    });
    hoja.addEventListener("cancel", (evento) => { evento.preventDefault(); cerrarHoja(hoja); });
    const pie = $("[data-pie]", hoja);
    if (pie) {
      $("[data-menos]", pie).addEventListener("click", () => { cantidad = Math.max(1, cantidad - 1); pintarPie(); });
      $("[data-mas]", pie).addEventListener("click", () => { cantidad = Math.min(20, cantidad + 1); pintarPie(); });
      $("[data-agregar-hoja]", pie).addEventListener("click", async (evento) => {
        const boton = evento.currentTarget;
        if (!actual || boton.disabled) return;
        boton.disabled = true;
        const ok = await agregar(actual.id, cantidad);
        boton.disabled = false;
        if (ok) cerrarHoja(hoja); else pintarPie();
      });
    }
  }

  /* ---------- la mesa: garzón y cuenta ---------- */

  const hojaMesa = $("[data-hoja-mesa]");
  const conPopover = typeof HTMLElement !== "undefined" && HTMLElement.prototype.hasOwnProperty("popover");

  function pasoMesa(nombre) {
    $$("[data-paso]", hojaMesa).forEach((paso) => { paso.hidden = paso.dataset.paso !== nombre; });
  }

  if (hojaMesa) {
    if (!conPopover) {
      // Navegadores sin popover (iOS 16): la hoja se abre con una clase.
      hojaMesa.removeAttribute("popover");
      hojaMesa.hidden = true;
      $$("[popovertarget='hoja-mesa']").forEach((boton) => boton.addEventListener("click", () => { hojaMesa.hidden = false; hojaMesa.classList.add("abierta-sin-popover"); }));
      hojaMesa.hidePopover = () => { hojaMesa.hidden = true; hojaMesa.classList.remove("abierta-sin-popover"); pasoMesa("elegir"); };
    }
    hojaMesa.addEventListener("toggle", (evento) => {
      if (evento.newState === "closed") setTimeout(() => pasoMesa("elegir"), 200);
    });
    $("[data-cerrar-mesa]", hojaMesa).addEventListener("click", () => (conPopover ? cerrarHoja(hojaMesa) : hojaMesa.hidePopover()));

    $$("form[data-llamar]", hojaMesa).forEach((form) => form.addEventListener("submit", async (evento) => {
      evento.preventDefault();
      const boton = $("button", form);
      if (boton.getAttribute("aria-busy") === "true") return;
      const tipo = new FormData(form).get("tipo");
      boton.setAttribute("aria-busy", "true");
      let respuesta = null;
      try {
        if (demo && demo.llamar) {
          respuesta = await demo.llamar(tipo);
        } else {
          const r = await fetch(form.action, {
            method: "POST", body: new FormData(form), credentials: "same-origin",
            headers: { Accept: "application/json" },
          });
          respuesta = await r.json().catch(() => null);
        }
      } catch (e) {
        respuesta = null;
      }
      boton.removeAttribute("aria-busy");
      if (!respuesta || !respuesta.ok) {
        avisar((respuesta && respuesta.mensaje) || T.error_red, "cerrar");
        return;
      }
      $("[data-listo-texto]", hojaMesa).textContent = respuesta.mensaje;
      const extra = $("[data-extra-listo]", hojaMesa);
      extra.replaceChildren();
      if (demo && demo.alListo) demo.alListo(tipo, extra);
      pasoMesa("listo");
      vibrar();
    }));
  }

  /* ---------- buscar y filtrar ---------- */

  const barra = $("[data-barra]");
  const cajaBusqueda = $("[data-busqueda]");
  const entrada = $("[data-buscar]");
  const abrirBusqueda = $("[data-abrir-busqueda]");
  const sinResultados = $("[data-sin-resultados]");
  const favoritos = $("#favoritos");
  const activos = new Set();
  let consulta = "";

  function filtrar() {
    const filtrando = !!consulta || activos.size > 0;
    let visibles = 0;
    $$("[data-seccion]").forEach((seccion) => {
      if (seccion === favoritos) {
        // Los favoritos repiten platos de las categorías: al buscar se esconden.
        seccion.hidden = filtrando;
        return;
      }
      let enSeccion = 0;
      $$("[data-plato]", seccion).forEach((plato) => {
        const etiquetas = (plato.dataset.etiquetas || "").split(" ");
        const calza = (!consulta || normalizar(plato.dataset.texto).includes(consulta))
          && [...activos].every((clave) => etiquetas.includes(clave));
        plato.hidden = !calza;
        if (calza) enSeccion += 1;
      });
      seccion.hidden = enSeccion === 0;
      visibles += enSeccion;
    });
    if (sinResultados) sinResultados.hidden = !filtrando || visibles > 0;
    $$("[data-pestanas] a").forEach((pestana) => {
      const destino = document.getElementById(pestana.hash.slice(1));
      pestana.hidden = !!destino && destino.hidden;
    });
  }

  function subirALaCarta() {
    const carta = $(".hoja-carta");
    if (!carta) return;
    const y = carta.getBoundingClientRect().top + window.scrollY;
    if (window.scrollY < y) window.scrollTo({ top: y, behavior: quietos() ? "auto" : "smooth" });
  }

  if (barra && cajaBusqueda && entrada) {
    abrirBusqueda.addEventListener("click", () => {
      cajaBusqueda.hidden = false;
      barra.classList.add("buscando");
      abrirBusqueda.setAttribute("aria-expanded", "true");
      subirALaCarta();
      entrada.focus({ preventScroll: true });
    });
    const cerrarBusqueda = () => {
      entrada.value = "";
      consulta = "";
      cajaBusqueda.hidden = true;
      barra.classList.remove("buscando");
      abrirBusqueda.setAttribute("aria-expanded", "false");
      filtrar();
      abrirBusqueda.focus({ preventScroll: true });
    };
    $("[data-cerrar-busqueda]", cajaBusqueda).addEventListener("click", cerrarBusqueda);
    entrada.addEventListener("keydown", (evento) => { if (evento.key === "Escape") cerrarBusqueda(); });
    entrada.addEventListener("input", () => { consulta = normalizar(entrada.value.trim()); filtrar(); });
  }

  $$("[data-filtro]").forEach((boton) => boton.addEventListener("click", () => {
    const clave = boton.dataset.filtro;
    const encender = !activos.has(clave);
    if (encender) activos.add(clave); else activos.delete(clave);
    boton.setAttribute("aria-pressed", String(encender));
    filtrar();
    subirALaCarta();
  }));

  /* ---------- pestañas que siguen la lectura ---------- */

  const pestanas = $("[data-pestanas]");
  if (pestanas && "IntersectionObserver" in window) {
    const porId = new Map($$("a", pestanas).map((a) => [a.hash.slice(1), a]));
    const enVista = new Set();
    const marcar = (id) => {
      const pestana = porId.get(id);
      if (!pestana || pestana.getAttribute("aria-current") === "true") return;
      porId.forEach((a) => a.removeAttribute("aria-current"));
      pestana.setAttribute("aria-current", "true");
      const izquierda = pestana.offsetLeft - (pestanas.clientWidth - pestana.offsetWidth) / 2;
      pestanas.scrollTo({ left: Math.max(0, izquierda), behavior: quietos() ? "auto" : "smooth" });
    };
    // Al llegar al pie, la última sección a la vista manda: una sección corta
    // al final nunca alcanza la parte de arriba y su pestaña no se encendía.
    let alFinal = false;
    const elegir = () => {
      const vistas = $$("[data-seccion]").filter((s) => enVista.has(s.id));
      const elegida = alFinal ? vistas[vistas.length - 1] : vistas[0];
      if (elegida) marcar(elegida.id);
    };
    const espia = new IntersectionObserver((entradas) => {
      entradas.forEach((e) => (e.isIntersecting ? enVista.add(e.target.id) : enVista.delete(e.target.id)));
      elegir();
    }, { rootMargin: "-90px 0px -55% 0px" });
    $$("[data-seccion]").forEach((seccion) => espia.observe(seccion));
    const pie = $(".pie-publico");
    if (pie) new IntersectionObserver(([e]) => { alFinal = e.isIntersecting; elegir(); }).observe(pie);
    pestanas.addEventListener("click", (evento) => {
      const a = evento.target.closest("a");
      if (a) marcar(a.hash.slice(1));
    });
  }

  // La barra se marca "pegada" cuando llega arriba (sombra fina, sin esquinas).
  if (barra && "IntersectionObserver" in window) {
    const testigo = document.createElement("div");
    testigo.setAttribute("aria-hidden", "true");
    testigo.style.cssText = "height:1px;margin-bottom:-1px";
    barra.before(testigo);
    new IntersectionObserver(([e]) => barra.classList.toggle("pegada", !e.isIntersecting && e.boundingClientRect.top < 0))
      .observe(testigo);
  }

  /* ---------- para la demo ---------- */

  window.Carta = { abrirPlato, avisar, actualizarPedido, pesos, rellenar, textos: T, platos, cerrarHoja };
  if (demo && demo.alIniciar) demo.alIniciar(window.Carta);
})();
