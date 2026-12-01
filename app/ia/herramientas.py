"""Funciones que la IA puede pedir. Todas son consultas de solo lectura.

A la IA solo le llegan nombres, zonas y cifras: nunca teléfonos, direcciones,
correos ni contraseñas.
"""
from datetime import date

from flask import url_for

from app import db
from app.models import (
    Calificacion, Categoria, ESTADO_NOMBRES, Solicitud, Tecnico, Usuario, Zona,
)
from app.servicios.routes import tecnicos_disponibles

DESCRIPCION_MAXIMA = 300


def texto(descripcion, opciones=None):
    campo = {"type": "string", "description": descripcion}
    if opciones:
        campo["enum"] = opciones
    return campo


def funcion(nombre, descripcion, propiedades, obligatorios=()):
    return {
        "type": "function",
        "name": nombre,
        "description": descripcion,
        "parameters": {
            "type": "object",
            "properties": propiedades,
            "required": list(obligatorios),
        },
    }


# =========================================================
# ASISTENTE DE SOLICITUD (CLIENTE)
# =========================================================

def herramientas_asistente():
    categorias = Categoria.query.filter_by(activa=True).order_by(Categoria.nombre)
    return [funcion(
        "buscar_tecnicos",
        "Busca técnicos reales que ofrecen un servicio, empezando por la zona "
        "del cliente. Úsala en cuanto sepas qué servicio necesita.",
        {
            "servicio": texto("Servicio que necesita el cliente.",
                              [c.nombre for c in categorias]),
            "descripcion": texto(
                "Resumen claro del problema para el técnico, en una o dos "
                "oraciones y sin datos personales."),
            "explicacion": texto(
                "Lo que leerá el cliente: en una o dos oraciones, qué puede estar "
                "pasando (causas probables, en palabras sencillas) y que el "
                "técnico lo confirmará en la visita. Si hay riesgo, primero la "
                "medida de seguridad."),
        },
        ("servicio", "descripcion", "explicacion"),
    )]


def mensaje_recomendacion(explicacion, datos):
    """Texto final del Asistente: la explicación del modelo y los técnicos
    que encontró la consulta (este texto no lo escribe el modelo)."""
    partes = [(explicacion or "").strip()]
    total = len(datos["tecnicos"])
    servicio = datos["servicio"].lower()
    if total == 0:
        partes.append(f"Por ahora no hay técnicos de {servicio} disponibles. "
                      "Intenta más tarde o revisa otros servicios en Pedir servicio.")
    else:
        donde = ("en tu zona" if datos["en_la_zona_del_cliente"]
                 else "de otras zonas, porque en la tuya no hay disponibles")
        cuantos = "un técnico" if total == 1 else f"{total} técnicos"
        partes.append(f"Abajo tienes {cuantos} de {servicio} {donde}. Elige uno "
                      "para abrir el formulario: tú revisas los datos y envías "
                      "la solicitud.")
    return "\n\n".join(p for p in partes if p)


def buscar_tecnicos(cliente, servicio, descripcion):
    """Devuelve (datos para la IA, tarjetas que se muestran al cliente)."""
    categoria = Categoria.query.filter_by(nombre=servicio, activa=True).first()
    if categoria is None:
        return {"error": "Ese servicio no existe."}, []

    tecnicos = tecnicos_disponibles(categoria.id, cliente.zona_id)
    en_su_zona = bool(tecnicos) or cliente.zona_id is None
    if not tecnicos:
        tecnicos = tecnicos_disponibles(categoria.id)

    tarjetas = []
    for tecnico in tecnicos[:5]:
        promedio, resenas = tecnico.calificacion_resumen
        tarjetas.append({
            "nombre": tecnico.usuario.nombre,
            "zona": str(tecnico.zona) if tecnico.zona else "Sin zona",
            # PostgreSQL devuelve el promedio como Decimal
            "calificacion": float(promedio) if promedio is not None else None,
            "resenas": resenas,
            "url": url_for(
                "servicios.solicitar", tecnico_id=tecnico.id,
                categoria_id=categoria.id,
                descripcion=(descripcion or "")[:DESCRIPCION_MAXIMA],
            ),
        })
    datos = {
        "servicio": categoria.nombre,
        "en_la_zona_del_cliente": en_su_zona,
        "tecnicos": [{k: t[k] for k in ("nombre", "zona", "calificacion", "resenas")}
                     for t in tarjetas],
    }
    return datos, tarjetas


# =========================================================
# ANALISTA DE REPORTES (PERSONAL INTERNO)
# =========================================================

def herramientas_analista():
    zonas = sorted({z.nombre for z in Zona.query})
    categorias = sorted(c.nombre for c in Categoria.query)
    return [
        funcion(
            "contar_solicitudes",
            "Cuenta solicitudes agrupadas, con filtros opcionales. Las fechas se "
            "refieren a la fecha del servicio y usan el formato AAAA-MM-DD.",
            {
                "agrupar_por": texto("Cómo agrupar el conteo.",
                                     ["categoria", "zona", "estado", "tecnico"]),
                "estado": texto("Solo este estado.", list(ESTADO_NOMBRES)),
                "categoria": texto("Solo este servicio.", categorias),
                "zona": texto("Solo esta zona.", zonas),
                "desde": texto("Fecha inicial, inclusive."),
                "hasta": texto("Fecha final, inclusive."),
            },
            ("agrupar_por",),
        ),
        funcion(
            "calificaciones_tecnicos",
            "Promedio de estrellas y número de reseñas visibles de cada técnico.",
            {"orden": texto("Qué técnicos van primero.", ["mejores", "peores"])},
        ),
        funcion(
            "contar_tecnicos",
            "Cuenta técnicos activos por zona o por servicio, incluidos los que "
            "tienen cero.",
            {"agrupar_por": texto("Cómo agrupar el conteo.", ["zona", "categoria"])},
            ("agrupar_por",),
        ),
    ]


def leer_fecha(valor):
    return date.fromisoformat(valor) if valor else None


def contar_solicitudes(agrupar_por, estado=None, categoria=None, zona=None,
                       desde=None, hasta=None):
    columnas = {
        "categoria": Categoria.nombre,
        "zona": Zona.nombre,
        "estado": Solicitud.estado,
        "tecnico": Usuario.nombre,
    }
    columna = columnas.get(agrupar_por)
    if columna is None:
        return {"error": "Agrupación no válida."}
    try:
        inicio, fin = leer_fecha(desde), leer_fecha(hasta)
    except ValueError:
        return {"error": "Las fechas deben tener el formato AAAA-MM-DD."}

    consulta = (
        db.session.query(columna, db.func.count(Solicitud.id))
        .select_from(Solicitud)
        .join(Categoria, Solicitud.categoria_id == Categoria.id)
        .outerjoin(Zona, Solicitud.zona_id == Zona.id)
        .join(Tecnico, Solicitud.tecnico_id == Tecnico.id)
        .join(Usuario, Tecnico.usuario_id == Usuario.id)
    )
    if estado:
        consulta = consulta.filter(Solicitud.estado == estado)
    if categoria:
        consulta = consulta.filter(Categoria.nombre == categoria)
    if zona:
        consulta = consulta.filter(Zona.nombre == zona)
    if inicio:
        consulta = consulta.filter(Solicitud.fecha_servicio >= inicio)
    if fin:
        consulta = consulta.filter(Solicitud.fecha_servicio <= fin)

    filas = (consulta.group_by(columna)
             .order_by(db.func.count(Solicitud.id).desc(), columna).all())
    grupos = [{"grupo": ESTADO_NOMBRES.get(nombre, nombre or "Sin zona"),
               "solicitudes": total} for nombre, total in filas]
    return {"total": sum(g["solicitudes"] for g in grupos), "grupos": grupos}


def calificaciones_tecnicos(orden="mejores"):
    promedio = db.func.avg(Calificacion.estrellas)
    filas = (
        db.session.query(Usuario.nombre, promedio, db.func.count(Calificacion.id))
        .select_from(Calificacion)
        .join(Solicitud, Calificacion.solicitud_id == Solicitud.id)
        .join(Tecnico, Solicitud.tecnico_id == Tecnico.id)
        .join(Usuario, Tecnico.usuario_id == Usuario.id)
        .filter(Calificacion.visible.is_(True))
        .group_by(Tecnico.id, Usuario.nombre)
        .order_by(promedio.asc() if orden == "peores" else promedio.desc())
        .limit(20).all()
    )
    return {"tecnicos": [
        {"nombre": nombre, "promedio": round(float(valor), 1), "resenas": resenas}
        for nombre, valor, resenas in filas
    ]}


def contar_tecnicos(agrupar_por):
    activos = Tecnico.query.join(Usuario).filter(Usuario.activo.is_(True)).all()
    if agrupar_por == "zona":
        conteo = {z.nombre: 0 for z in Zona.query.filter_by(activa=True)}
        for tecnico in activos:
            if tecnico.zona:
                conteo[tecnico.zona.nombre] = conteo.get(tecnico.zona.nombre, 0) + 1
    elif agrupar_por == "categoria":
        conteo = {c.nombre: 0 for c in Categoria.query.filter_by(activa=True)}
        for tecnico in activos:
            for categoria in tecnico.categorias_activas:
                conteo[categoria.nombre] += 1
    else:
        return {"error": "Agrupación no válida."}
    return {"grupos": [{"grupo": k, "tecnicos": v} for k, v in
                       sorted(conteo.items(), key=lambda par: (-par[1], par[0]))]}


FUNCIONES_ANALISTA = {
    "contar_solicitudes": contar_solicitudes,
    "calificaciones_tecnicos": calificaciones_tecnicos,
    "contar_tecnicos": contar_tecnicos,
}


def ejecutar_analista(nombre, argumentos):
    funcion_pedida = FUNCIONES_ANALISTA.get(nombre)
    if funcion_pedida is None:
        return {"error": "Esa consulta no existe."}
    try:
        return funcion_pedida(**argumentos)
    except TypeError:
        return {"error": "Parámetros no válidos."}
