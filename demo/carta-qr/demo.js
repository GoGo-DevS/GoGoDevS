(() => {
  // Demo estática: nada sale de este teléfono. Cada acción explica qué
  // pasaría en la versión real.
  const avisos = JSON.parse(document.getElementById("avisos-demo").textContent);
  const caja = document.createElement("div");
  caja.className = "aviso-flotante";
  caja.setAttribute("role", "status");
  caja.setAttribute("aria-live", "polite");
  document.body.appendChild(caja);
  let reloj = null;
  const avisar = (clave) => {
    caja.textContent = avisos[clave] || "";
    caja.classList.add("visible");
    clearTimeout(reloj);
    reloj = setTimeout(() => caja.classList.remove("visible"), 4200);
  };
  document.addEventListener("submit", (evento) => {
    const formulario = evento.target.closest("[data-demo]");
    if (!formulario) return;
    evento.preventDefault();
    avisar(formulario.dataset.demo);
  });
  document.addEventListener("click", (evento) => {
    const enlace = evento.target.closest("a[data-demo]");
    if (!enlace) return;
    evento.preventDefault();
    avisar(enlace.dataset.demo);
  });
  caja.addEventListener("click", () => caja.classList.remove("visible"));
  // Atajo de la franja: abre el primer plato que tiene 3D.
  const atajo = document.querySelector("[data-demo-3d]");
  const primero = document.querySelector(".boton-3d");
  if (atajo && primero) atajo.addEventListener("click", () => primero.click());
})();
