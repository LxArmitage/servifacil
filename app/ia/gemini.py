"""Conversación con Gemini mediante llamadas a funciones.

El modelo nunca toca la base de datos: pide una función por su nombre, la
aplicación la ejecuta y le devuelve el resultado.
"""
import json

from flask import current_app

# Vueltas máximas de función y respuesta en un solo mensaje del usuario
MAX_VUELTAS = 4
TIEMPO_MAXIMO_MS = 25_000


class IANoDisponible(Exception):
    """El mensaje de la excepción es el texto que se le muestra al usuario."""


def esta_configurada():
    return bool(current_app.config["GEMINI_API_KEY"])


def crear_cliente():
    # Se importa aquí porque el SDK es pesado y solo lo usan los chats
    from google import genai
    return genai.Client(
        api_key=current_app.config["GEMINI_API_KEY"],
        http_options={"timeout": TIEMPO_MAXIMO_MS},
    )


def resultado_de(llamada, ejecutar):
    return {
        "type": "function_result",
        "name": llamada.name,
        "call_id": llamada.id,
        "result": [{"type": "text", "text": json.dumps(
            ejecutar(llamada.name, llamada.arguments or {}), ensure_ascii=False,
        )}],
    }


def conversar(mensaje, instrucciones, herramientas, ejecutar, anterior=None):
    """Devuelve (texto de la respuesta, id de la interacción).

    `ejecutar(nombre, argumentos)` corre la función que pidió el modelo y
    `anterior` es el id de la interacción previa de la conversación.
    """
    if not esta_configurada():
        raise IANoDisponible("El chat no está disponible en este momento.")

    opciones = dict(
        model=current_app.config["GEMINI_MODELO"],
        system_instruction=instrucciones,
        tools=herramientas,
    )
    try:
        cliente = crear_cliente()
        entrada = mensaje
        for _ in range(MAX_VUELTAS):
            if anterior:
                opciones["previous_interaction_id"] = anterior
            respuesta = cliente.interactions.create(input=entrada, **opciones)
            anterior = respuesta.id
            llamadas = [p for p in respuesta.steps or [] if p.type == "function_call"]
            if not llamadas:
                return (respuesta.output_text or "").strip(), respuesta.id
            entrada = [resultado_de(llamada, ejecutar) for llamada in llamadas]
    except Exception as error:  # cualquier falla del servicio externo
        current_app.logger.exception("Falló la llamada a Gemini")
        if getattr(error, "status_code", None) == 429:
            raise IANoDisponible(
                "Se agotó la cuota gratuita de la IA. Intenta más tarde; el resto "
                "de ServiFácil sigue funcionando."
            ) from error
        raise IANoDisponible(
            "La IA no está disponible en este momento. El resto de ServiFácil "
            "sigue funcionando."
        ) from error
    raise IANoDisponible("No se pudo completar la respuesta. Intenta de nuevo.")
