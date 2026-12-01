// Chat de los asistentes con IA. Todo el texto se inserta con textContent,
// así una respuesta nunca se interpreta como HTML.
(function () {
    const formulario = document.getElementById("chat-formulario");
    const campo = document.getElementById("chat-texto");
    const boton = formulario.querySelector("button");
    const mensajes = document.getElementById("chat-mensajes");
    const tecnicos = document.getElementById("chat-tecnicos");

    function agregar(texto, clase) {
        const mensaje = document.createElement("div");
        mensaje.className = "chat-mensaje " + clase;
        mensaje.textContent = texto;
        mensajes.appendChild(mensaje);
        mensajes.scrollTop = mensajes.scrollHeight;
        return mensaje;
    }

    function textoCalificacion(tecnico) {
        if (tecnico.calificacion === null) {
            return "Sin calificaciones";
        }
        return tecnico.calificacion + " de 5 (" + tecnico.resenas + " reseñas)";
    }

    function mostrarTecnicos(lista) {
        tecnicos.replaceChildren();
        if (!lista || lista.length === 0) {
            return;
        }
        const titulo = document.createElement("h2");
        titulo.textContent = "Técnicos recomendados";
        tecnicos.appendChild(titulo);
        lista.forEach(function (tecnico) {
            const fila = document.createElement("div");
            fila.className = "chat-tecnico";
            const datos = document.createElement("div");
            datos.textContent = tecnico.nombre + " · " + tecnico.zona + " · " +
                textoCalificacion(tecnico);
            const enlace = document.createElement("a");
            enlace.className = "btn btn-primary btn-sm";
            enlace.href = tecnico.url;
            enlace.textContent = "Solicitar";
            fila.append(datos, enlace);
            tecnicos.appendChild(fila);
        });
    }

    async function enviar(texto) {
        const respuesta = await fetch(formulario.dataset.url, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "X-CSRFToken": formulario.dataset.csrf,
            },
            body: JSON.stringify({ mensaje: texto }),
        });
        const tipo = respuesta.headers.get("Content-Type") || "";
        if (!tipo.includes("application/json")) {
            throw new Error("La sesión expiró. Recarga la página.");
        }
        const datos = await respuesta.json();
        if (!respuesta.ok) {
            throw new Error(datos.error);
        }
        return datos;
    }

    formulario.addEventListener("submit", async function (evento) {
        evento.preventDefault();
        const texto = campo.value.trim();
        if (!texto) {
            return;
        }
        agregar(texto, "chat-usuario");
        campo.value = "";
        boton.disabled = true;
        const espera = agregar("Leyendo tu mensaje...", "chat-ia chat-espera");
        // El texto de espera avanza para que se note que sigue trabajando
        const esAnalista = formulario.dataset.url.includes("analista");
        const avisos = [
            [2500, esAnalista ? "Consultando la base de datos..."
                              : "Pensando qué puede estar pasando..."],
            [6000, esAnalista ? "Preparando las cifras..."
                              : "Buscando técnicos en tu zona..."],
            [12000, "Ya casi. La IA tiene mucha demanda en este momento..."],
        ].map(function (aviso) {
            return setTimeout(function () { espera.textContent = aviso[1]; }, aviso[0]);
        });
        try {
            const datos = await enviar(texto);
            avisos.forEach(clearTimeout);
            espera.remove();
            agregar(datos.respuesta, "chat-ia");
            mostrarTecnicos(datos.tecnicos);
        } catch (error) {
            avisos.forEach(clearTimeout);
            espera.remove();
            agregar(error.message || "No se pudo enviar el mensaje.", "chat-error");
        }
        boton.disabled = false;
        campo.focus();
    });

    campo.addEventListener("keydown", function (evento) {
        if (evento.key === "Enter" && !evento.shiftKey) {
            evento.preventDefault();
            formulario.requestSubmit();
        }
    });

    mensajes.scrollTop = mensajes.scrollHeight;
})();
