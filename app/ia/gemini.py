"""Conversación con Gemini mediante llamadas a funciones.

El modelo nunca toca la base de datos: pide una función por su nombre, la
aplicación la ejecuta y le devuelve el resultado.

Si un modelo está saturado o falla, se intenta con el siguiente de
GEMINI_MODELOS, así el chat sigue respondiendo.
"""
import json
import time
from decimal import Decimal

from flask import current_app

# Vueltas máximas de función y respuesta en un solo mensaje del usuario
MAX_VUELTAS = 4
# Tope por llamada: un modelo sano contesta en pocos segundos; si tarda más
# se pasa al siguiente en vez de hacer esperar al usuario
TIEMPO_MAXIMO_MS = 15_000

# Modelos a los que se les pide razonar poco (documentado como "low")
PENSAMIENTO_BAJO = {"gemini-3.8-flash", "gemini-3.6-flash"}

# Un modelo saturado se salta durante unos minutos para no esperar su error
PAUSA_SATURADO = 30 * 60
_saturados = {}


def modelos_en_orden():
    """GEMINI_MODELOS, con los saturados al final (no se descartan del todo)."""
    ahora = time.monotonic()
    modelos = current_app.config["GEMINI_MODELOS"]
    libres = [m for m in modelos if _saturados.get(m, 0) <= ahora]
    return libres + [m for m in modelos if m not in libres]


def olvidar_saturados():
    _saturados.clear()


class IANoDisponible(Exception):
    """El mensaje de la excepción es el texto que se le muestra al usuario."""


class RespuestaFinal:
    """Lo que devuelve una función que ya contesta al usuario.

    Así la conversación termina en esa llamada y no se espera una segunda
    respuesta del modelo (la mitad del tiempo).
    """

    def __init__(self, texto):
        self.texto = texto


def esta_configurada():
    return bool(current_app.config["GEMINI_API_KEY"])


def crear_cliente():
    # Se importa aquí porque el SDK es pesado y solo lo usan los chats
    from google import genai
    return genai.Client(
        api_key=current_app.config["GEMINI_API_KEY"],
        # Sin reintentos del SDK: si un modelo está saturado se pasa al
        # siguiente. (attempts=1 aún hace un reintento; limitarlo a un código
        # que la API no devuelve lo evita.)
        http_options={
            "timeout": TIEMPO_MAXIMO_MS,
            "retry_options": {"attempts": 1, "http_status_codes": [599]},
        },
    )


def a_json(valor):
    """Valores que json no convierte solo (PostgreSQL entrega Decimal)."""
    if isinstance(valor, Decimal):
        return float(valor)
    return str(valor)


def paso_resultado(llamada, salida):
    return {
        "type": "function_result",
        "name": llamada.name,
        "call_id": llamada.id,
        "result": [{"type": "text", "text": json.dumps(
            salida, ensure_ascii=False, default=a_json,
        )}],
    }


def resultado_de(llamada, ejecutar):
    return paso_resultado(llamada, ejecutar(llamada.name, llamada.arguments or {}))


def conversar_con(cliente, modelo, mensaje, instrucciones, herramientas, ejecutar,
                  anterior):
    opciones = dict(model=modelo, system_instruction=instrucciones, tools=herramientas)
    if modelo in PENSAMIENTO_BAJO:
        # Menos razonamiento interno = respuesta más rápida; basta para el chat
        opciones["generation_config"] = {"thinking_level": "low"}
    entrada = mensaje
    for _ in range(MAX_VUELTAS):
        if anterior:
            opciones["previous_interaction_id"] = anterior
        respuesta = cliente.interactions.create(
            input=entrada, timeout=TIEMPO_MAXIMO_MS / 1000, **opciones)
        anterior = respuesta.id
        llamadas = [p for p in respuesta.steps or [] if p.type == "function_call"]
        if not llamadas:
            return (respuesta.output_text or "").strip(), respuesta.id
        entrada = []
        for llamada in llamadas:
            salida = ejecutar(llamada.name, llamada.arguments or {})
            if isinstance(salida, RespuestaFinal):
                # Sin id: la interacción quedó esperando el resultado de la
                # función, así que la siguiente pregunta empieza de nuevo
                return salida.texto, None
            entrada.append(paso_resultado(llamada, salida))
    raise RuntimeError("El modelo pidió demasiadas funciones seguidas.")


def conversar(mensaje, instrucciones, herramientas, ejecutar, anterior=None):
    """Devuelve (texto de la respuesta, id de la interacción).

    `ejecutar(nombre, argumentos)` corre la función que pidió el modelo y
    `anterior` es el id de la interacción previa de la conversación.
    """
    if not esta_configurada():
        raise IANoDisponible("El chat no está disponible en este momento.")

    cuota_agotada = False
    try:
        cliente = crear_cliente()
    except Exception as error:
        current_app.logger.exception("No se pudo crear el cliente de Gemini")
        raise IANoDisponible("La IA no está disponible en este momento.") from error

    for numero, modelo in enumerate(modelos_en_orden()):
        try:
            # El respaldo empieza la conversación de nuevo: el id anterior
            # puede pertenecer a otro modelo
            return conversar_con(cliente, modelo, mensaje, instrucciones,
                                 herramientas, ejecutar,
                                 anterior if numero == 0 else None)
        except Exception as error:  # cualquier falla del servicio externo
            current_app.logger.warning("Falló Gemini con %s: %s", modelo, error)
            codigo = getattr(error, "status_code", None)
            if codigo == 429:
                cuota_agotada = True
            if codigo in (429, 500, 503) or "timed out" in str(error).lower():
                _saturados[modelo] = time.monotonic() + PAUSA_SATURADO

    if cuota_agotada:
        raise IANoDisponible(
            "Se agotó la cuota gratuita de la IA. Intenta más tarde; el resto "
            "de ServiFácil sigue funcionando."
        )
    raise IANoDisponible(
        "La IA no está disponible en este momento. El resto de ServiFácil "
        "sigue funcionando."
    )
