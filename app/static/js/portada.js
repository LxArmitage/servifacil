// Movimiento de la portada: logo lanzado al abrir, títulos letra por letra y
// secciones que aparecen al llegar a ellas. Sin JavaScript todo se ve igual,
// solo que sin animación.
(function () {
    const raiz = document.documentElement;
    const sinMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const intro = document.getElementById("intro");

    function leer(clave) {
        try { return sessionStorage.getItem(clave); } catch (e) { return null; }
    }

    function guardar(clave) {
        try { sessionStorage.setItem(clave, "1"); } catch (e) { /* sin almacenamiento */ }
    }

    // ---------- Intro: solo la primera vez en la sesión ----------
    let retraso = 0.15;
    if (intro) {
        if (sinMovimiento || leer("servifacil-intro")) {
            intro.remove();
        } else {
            guardar("servifacil-intro");
            intro.classList.add("intro-activa");
            retraso = 1.75;
            const cerrar = function () { intro.remove(); };
            intro.addEventListener("animationend", function (evento) {
                if (evento.target === intro) { cerrar(); }
            });
            // Un clic la salta
            intro.addEventListener("click", cerrar);
        }
    }

    if (sinMovimiento) {
        return;
    }
    raiz.classList.add("con-movimiento");
    raiz.style.setProperty("--retraso-ilustracion", (retraso + 0.2).toFixed(2) + "s");

    // ---------- Títulos letra por letra ----------
    document.querySelectorAll("[data-letras]").forEach(function (titulo) {
        const texto = titulo.textContent.trim();
        titulo.setAttribute("aria-label", texto);
        titulo.textContent = "";
        let indice = 0;
        texto.split(" ").forEach(function (palabra, numero) {
            if (numero > 0) { titulo.append(" "); }
            const caja = document.createElement("span");
            caja.className = "palabra";
            caja.setAttribute("aria-hidden", "true");
            for (const letra of palabra) {
                const pieza = document.createElement("span");
                pieza.className = "letra";
                pieza.textContent = letra;
                pieza.style.animationDelay = (retraso + indice * 0.028).toFixed(3) + "s";
                caja.appendChild(pieza);
                indice += 1;
            }
            titulo.appendChild(caja);
        });
    });

    // ---------- Secciones al hacer scroll ----------
    const elementos = document.querySelectorAll("[data-revelar]");
    if (!("IntersectionObserver" in window)) {
        elementos.forEach(function (e) { e.classList.add("visible"); });
        return;
    }
    const observador = new IntersectionObserver(function (entradas) {
        entradas.forEach(function (entrada) {
            if (entrada.isIntersecting) {
                entrada.target.classList.add("visible");
                observador.unobserve(entrada.target);
            }
        });
    }, { rootMargin: "0px 0px -80px 0px" });
    elementos.forEach(function (e) { observador.observe(e); });
})();
