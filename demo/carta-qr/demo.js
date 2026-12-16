/* Demo estática de la carta: contesta en vez del servidor. Nada sale de
   este teléfono. Se carga ANTES que carta.js, que llama a estas funciones. */
(() => {
  "use strict";
  const D = JSON.parse(document.getElementById("datos-demo").textContent);
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const quietos = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const pedido = new Map();
  let carta = null;

  const icono = (nombre) => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("class", "icono"); svg.setAttribute("aria-hidden", "true");
    const uso = document.createElementNS("http://www.w3.org/2000/svg", "use");
    uso.setAttribute("href", "#i-" + nombre); svg.appendChild(uso);
    return svg;
  };
  const nodo = (etiqueta, clase, ...hijos) => {
    const n = document.createElement(etiqueta);
    if (clase) n.className = clase;
    n.append(...hijos.filter((h) => h !== null && h !== undefined));
    return n;
  };
  const hora = () => new Date().toLocaleTimeString(D.idioma === "en" ? "en-US" : "es-CL", { hour: "2-digit", minute: "2-digit", hour12: false });
  const resumen = () => {
    let unidades = 0, total = 0;
    pedido.forEach(({ plato, cantidad }) => { unidades += cantidad; total += plato.precio * cantidad; });
    return { unidades, total };
  };
  const refrescarBarra = () => { const r = resumen(); carta.actualizarPedido(r.unidades, carta.pesos(r.total)); };

  /* ---------- pedido ---------- */

  const hojaPedido = $("#pedido-demo");
  function pintarPedido() {
    const lineas = $("[data-demo-lineas]", hojaPedido);
    lineas.replaceChildren();
    pedido.forEach(({ plato, cantidad }, id) => {
      const foto = plato.foto
        ? Object.assign(document.createElement("img"), { className: "foto-plato", src: plato.foto, alt: "", width: 56, height: 56 })
        : nodo("span", "foto-plato foto-vacia", plato.nombre.slice(0, 1));
      const menos = nodo("button", "", icono(cantidad === 1 ? "cerrar" : "menos"));
      menos.type = "button"; menos.setAttribute("aria-label", cantidad === 1 ? D.quitar : D.uno_menos);
      menos.addEventListener("click", () => { cambiar(id, -1); });
      const mas = nodo("button", "", icono("mas"));
      mas.type = "button"; mas.setAttribute("aria-label", D.uno_mas); mas.disabled = cantidad >= 20;
      mas.addEventListener("click", () => { cambiar(id, 1); });
      lineas.append(nodo("div", "linea-pedido", foto,
        nodo("div", "linea-datos", nodo("strong", "", plato.nombre), nodo("small", "", plato.precio_texto)),
        nodo("div", "linea-lado", nodo("span", "linea-subtotal", carta.pesos(plato.precio * cantidad)),
          nodo("div", "contador contador-chico", menos, nodo("output", "", String(cantidad)), mas))));
    });
    const vacio = pedido.size === 0;
    $("[data-demo-vacio]", hojaPedido).hidden = !vacio;
    lineas.hidden = vacio;
    $("[data-demo-total-fila]", hojaPedido).hidden = vacio;
    $("[data-demo-total]", hojaPedido).textContent = carta.pesos(resumen().total);
    $("[data-demo-enviar]", hojaPedido).disabled = vacio;
  }
  function cambiar(id, delta) {
    const linea = pedido.get(id);
    if (!linea) return;
    linea.cantidad = Math.min(20, linea.cantidad + delta);
    if (linea.cantidad <= 0) pedido.delete(id);
    pintarPedido(); refrescarBarra();
  }
  function pasoPedido(nombre) {
    $$("[data-demo-paso]", hojaPedido).forEach((p) => { p.hidden = p.dataset.demoPaso !== nombre; });
  }
  function enviar() {
    const numero = "#" + (11 + Math.floor(Math.random() * 30));
    $("[data-demo-enviado]", hojaPedido).textContent = D.enviado.replace("{numero}", numero);
    const lista = nodo("ul", "");
    pedido.forEach(({ plato, cantidad }) => lista.append(nodo("li", "", nodo("b", "", String(cantidad)), " " + plato.nombre)));
    $("[data-demo-comanda]", hojaPedido).replaceChildren(
      nodo("div", "comanda-cabeza", nodo("strong", "", numero), nodo("span", "", D.mesa || D.web), nodo("time", "", hora())),
      lista);
    const pasos = $$("[data-demo-estado]", hojaPedido);
    pasos.forEach((p, i) => { p.classList.toggle("alcanzado", i === 0); p.classList.toggle("actual", i === 0); });
    pedido.clear(); refrescarBarra();
    pasoPedido("enviado");
    hojaPedido.scrollTop = 0;
    // El botón Enviar quedó oculto: el foco pasa al título del paso nuevo.
    $("[data-demo-enviado]", hojaPedido).focus({ preventScroll: true });
    // La cocina "acepta" el pedido: el paso avanza solo, como en el seguimiento real.
    setTimeout(() => {
      pasos[0].classList.remove("actual");
      pasos[1].classList.add("alcanzado", "actual");
    }, quietos() ? 0 : 1600);
  }

  /* ---------- bienvenida ---------- */

  function iniciarIntro() {
    const intro = $("#intro-demo");
    if (!intro) return;
    let visto = false;
    try { visto = sessionStorage.getItem("mostrador-demo-intro") === "1"; } catch (e) { visto = false; }
    if (visto || location.hash) return;
    setTimeout(() => {
      if (document.querySelector("dialog[open]")) return;
      intro.showModal();
      try { sessionStorage.setItem("mostrador-demo-intro", "1"); } catch (e) { /* modo privado */ }
    }, quietos() ? 300 : 1300);
  }

  function primerPlato3d() {
    for (const plato of carta.platos.values()) if (plato.modelo) return plato;
    return null;
  }

  /* ---------- lo que pide carta.js ---------- */

  window.MostradorDemo = {
    alIniciar(api) {
      carta = api;
      document.addEventListener("click", (evento) => {
        const cerrar = evento.target.closest("[data-demo-cerrar]");
        if (cerrar) { carta.cerrarHoja(cerrar.closest("dialog")); return; }
        const ver3d = evento.target.closest("[data-demo-3d]");
        if (ver3d) {
          const plato = primerPlato3d();
          const dialogo = ver3d.closest("dialog");
          if (dialogo) dialogo.close();
          if (plato) carta.abrirPlato(plato.id, "3d");
        }
      });
      $$("dialog.hoja-demo").forEach((d) => d.addEventListener("cancel", (e) => { e.preventDefault(); carta.cerrarHoja(d); }));
      $("[data-demo-enviar]", hojaPedido).addEventListener("click", enviar);
      iniciarIntro();
    },
    async agregar(plato, cantidad) {
      if (plato.agotado) return { ok: false, mensaje: carta.rellenar(carta.textos.agotado_msg, { nombre: plato.nombre }) };
      const linea = pedido.get(plato.id) || { plato, cantidad: 0 };
      linea.cantidad = Math.min(20, linea.cantidad + cantidad);
      pedido.set(plato.id, linea);
      const r = resumen();
      return { ok: true, unidades: r.unidades, total_texto: carta.pesos(r.total),
               mensaje: carta.rellenar(carta.textos.agregado, { nombre: plato.nombre }) };
    },
    async llamar(tipo) {
      return { ok: true, mensaje: tipo === "CUENTA" ? D.cuenta_ok : D.garzon_ok };
    },
    alListo(tipo, caja) {
      const cuenta = tipo === "CUENTA";
      caja.append(nodo("div", "demo-local",
        nodo("p", "demo-rotulo", D.local_ve),
        nodo("div", "llamado-demo", nodo("span", "opcion-icono", icono(cuenta ? "cuenta" : "garzon")),
          nodo("span", "", nodo("strong", "", D.mesa), nodo("small", "", (cuenta ? D.pide_cuenta : D.llama) + " · " + D.ahora)))));
    },
    abrirPedido() {
      pasoPedido("pedido");
      pintarPedido();
      hojaPedido.showModal();
    },
  };
})();
