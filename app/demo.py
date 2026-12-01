from datetime import datetime, time, timedelta

from app import db
from app.fechas import hoy_durango
from app.models import (
    Calificacion, Categoria, Cliente, Solicitud, Tecnico, Usuario, Zona,
)

# Contraseña de las cuentas de demostración. No es secreta: los datos son
# ficticios y las cuentas están en el README para que se pueda probar la app.
# El administrador no se crea aquí; sigue usando ADMIN_PASSWORD.
PASSWORD_DEMO = "demo1234"

# (correo, nombre, teléfono, zona)
CLIENTES = [
    ("cliente@servifacil.test", "María López", "618 555 0101", "Centro"),
    ("cliente2@servifacil.test", "Carlos Herrera", "618 555 0102", "Nuevo Durango"),
    ("cliente3@servifacil.test", "Lucía Fernández", "618 555 0103", "Guadalupe Victoria"),
]

# (correo, nombre, teléfono, zona, descripción, servicios)
TECNICOS = [
    ("tecnico@servifacil.test", "Jorge Ramírez", "618 555 0201", "Centro",
     "Plomero y electricista con 10 años de experiencia.",
     ["Plomería", "Electricidad"]),
    ("tecnico2@servifacil.test", "Ana Morales", "618 555 0202", "Nuevo Durango",
     "Limpieza de casas y oficinas, con material incluido.",
     ["Limpieza", "Jardinería"]),
    ("tecnico3@servifacil.test", "Luis Castillo", "618 555 0203", "Centro",
     "Reparación de muebles y pintura de interiores.",
     ["Carpintería", "Pintura"]),
    ("tecnico4@servifacil.test", "Pedro Salas", "618 555 0204", "Guadalupe Victoria",
     "Instalaciones eléctricas y fugas de agua.",
     ["Electricidad", "Plomería"]),
]

# (cliente, técnico, servicio, días desde hoy, estado, descripción, estrellas, reseña)
SOLICITUDES = [
    (0, 0, "Plomería", -30, "terminado", "Fuga de agua debajo del fregadero.",
     5, "Llegó puntual y dejó todo limpio."),
    (1, 0, "Electricidad", -24, "terminado", "Cambiar tres contactos de la sala.",
     4, "Buen trabajo, tardó un poco más de lo acordado."),
    (2, 3, "Plomería", -21, "terminado", "Instalar una llave nueva en el baño.",
     4, "Quedó bien y el precio fue justo."),
    (0, 2, "Pintura", -18, "terminado", "Pintar dos recámaras.",
     5, "Muy buen acabado."),
    (1, 1, "Limpieza", -14, "terminado", "Limpieza general después de una obra.",
     5, "La casa quedó impecable."),
    (2, 1, "Jardinería", -10, "terminado", "Podar el pasto y los arbustos.",
     3, "Cumplió, pero llegó tarde."),
    (0, 2, "Carpintería", -7, "terminado", "Ajustar las puertas del closet.",
     None, None),
    (1, 3, "Electricidad", -5, "rechazado", "Revisar el cableado de la cochera.",
     None, None),
    (2, 0, "Plomería", -3, "cancelado", "Destapar el drenaje del patio.",
     None, None),
    (1, 0, "Electricidad", 1, "en_camino", "Instalar una lámpara en el comedor.",
     None, None),
    (2, 0, "Plomería", 2, "aceptado", "Revisar el flotador del tinaco.",
     None, None),
    (0, 0, "Plomería", 3, "pendiente", "Cambiar la llave de la regadera.",
     None, None),
]


# Segundo lote: más clientes y especialistas para probar con más datos.
# Los índices de SOLICITUDES_2 se refieren a CLIENTES_2 y TECNICOS_2.
CLIENTES_2 = [
    ("cliente4@servifacil.test", "Rosa Martínez", "618 555 0104", "Fraccionamiento Fátima"),
    ("cliente5@servifacil.test", "Miguel Ángel Soto", "618 555 0105", "Centro"),
    ("cliente6@servifacil.test", "Daniela Ríos", "618 555 0106", "Nuevo Durango"),
    ("cliente7@servifacil.test", "Alejandro Vega", "618 555 0107", "Guadalupe Victoria"),
    ("cliente8@servifacil.test", "Sofía Navarro", "618 555 0108", "Fraccionamiento Fátima"),
]

TECNICOS_2 = [
    ("tecnico5@servifacil.test", "Raúl Mendoza", "618 555 0205", "Fraccionamiento Fátima",
     "Especialista en fugas, tinacos y calentadores.", ["Plomería"]),
    ("tecnico6@servifacil.test", "Elena Torres", "618 555 0206", "Fraccionamiento Fátima",
     "Electricista: contactos, centros de carga y lámparas.", ["Electricidad"]),
    ("tecnico7@servifacil.test", "Fernando Ibarra", "618 555 0207", "Nuevo Durango",
     "Muebles a medida, puertas y closets.", ["Carpintería"]),
    ("tecnico8@servifacil.test", "Patricia Gómez", "618 555 0208", "Guadalupe Victoria",
     "Limpieza profunda de casas y oficinas.", ["Limpieza"]),
    ("tecnico9@servifacil.test", "Héctor Valdez", "618 555 0209", "Centro",
     "Poda, pasto y sistemas de riego.", ["Jardinería"]),
    ("tecnico10@servifacil.test", "Mónica Reyes", "618 555 0210", "Fraccionamiento Fátima",
     "Pintura de interiores, fachadas e impermeabilización.", ["Pintura"]),
    ("tecnico11@servifacil.test", "Javier Luna", "618 555 0211", "Nuevo Durango",
     "Destapes, drenaje y cambio de tuberías.", ["Plomería"]),
    ("tecnico12@servifacil.test", "Claudia Herrera", "618 555 0212", "Centro",
     "Instalaciones eléctricas residenciales y revisión de fallas.", ["Electricidad"]),
]

SOLICITUDES_2 = [
    (0, 0, "Plomería", -20, "terminado", "Cambiar el flotador del tinaco.",
     5, "Rápido y muy amable."),
    (1, 1, "Electricidad", -15, "terminado", "Revisar un apagador que hace chispa.",
     5, "Explicó todo y lo dejó funcionando."),
    (2, 2, "Carpintería", -12, "terminado", "Reparar la puerta de la cocina.",
     4, "Buen trabajo."),
    (3, 3, "Limpieza", -9, "terminado", "Limpieza profunda de la casa.",
     5, "Excelente servicio."),
    (4, 5, "Pintura", -6, "terminado", "Pintar la fachada.",
     4, "Quedó bonito, tardó un día más."),
    (0, 4, "Jardinería", -4, "terminado", "Podar el jardín del frente.",
     3, "Bien, pero dejó basura."),
    (4, 0, "Plomería", 1, "aceptado", "Fuga en la tubería del patio.",
     None, None),
    (2, 6, "Plomería", 2, "pendiente", "Destapar el drenaje del baño.",
     None, None),
    (3, 7, "Electricidad", 3, "pendiente", "Instalar un contacto en la cocina.",
     None, None),
]

LOTES = [
    (CLIENTES, TECNICOS, SOLICITUDES),
    (CLIENTES_2, TECNICOS_2, SOLICITUDES_2),
]


def cargar_demo():
    """Crea cuentas y solicitudes de ejemplo para presentar la aplicación.
    Cada lote se carga una sola vez y no modifica los datos que ya existen."""
    for clientes, tecnicos, solicitudes in LOTES:
        cargar_lote(clientes, tecnicos, solicitudes)


def cargar_lote(datos_clientes, datos_tecnicos, datos_solicitudes):
    if Usuario.query.filter_by(correo=datos_clientes[0][0]).first():
        return

    zonas = {z.nombre: z for z in Zona.query.all()}
    categorias = {c.nombre: c for c in Categoria.query.all()}

    # Si faltan catálogos porque se editaron a mano, no se carga nada
    servicios_usados = {s for t in datos_tecnicos for s in t[5]}
    if not servicios_usados <= set(categorias):
        return

    def nuevo_usuario(correo, nombre, rol):
        usuario = Usuario(nombre=nombre, correo=correo, rol=rol)
        usuario.set_password(PASSWORD_DEMO)
        return usuario

    clientes = []
    for correo, nombre, telefono, zona in datos_clientes:
        clientes.append(Cliente(
            usuario=nuevo_usuario(correo, nombre, "cliente"),
            telefono=telefono, zona=zonas.get(zona),
        ))

    tecnicos = []
    for correo, nombre, telefono, zona, descripcion, servicios in datos_tecnicos:
        tecnicos.append(Tecnico(
            usuario=nuevo_usuario(correo, nombre, "tecnico"),
            telefono=telefono, zona=zonas.get(zona), descripcion=descripcion,
            categorias=[categorias[s] for s in servicios],
        ))

    db.session.add_all(clientes + tecnicos)

    hoy = hoy_durango()
    for i_cliente, i_tecnico, servicio, dias, estado, descripcion, estrellas, resena \
            in datos_solicitudes:
        cliente = clientes[i_cliente]
        fecha_servicio = hoy + timedelta(days=dias)
        # Cada solicitud se hizo dos días antes del servicio (o de hoy)
        creada = datetime.combine(min(fecha_servicio, hoy) - timedelta(days=2),
                                  time(17, 0))
        solicitud = Solicitud(
            cliente=cliente, tecnico=tecnicos[i_tecnico],
            categoria=categorias[servicio], zona=cliente.zona,
            direccion=f"Calle Ejemplo {100 + i_cliente * 10 + i_tecnico}",
            fecha_servicio=fecha_servicio, descripcion=descripcion,
            estado=estado, creada=creada, actualizada=creada,
        )
        db.session.add(solicitud)
        if estrellas:
            db.session.add(Calificacion(
                solicitud=solicitud, estrellas=estrellas, comentario=resena,
                creada=creada + timedelta(days=2),
            ))

    db.session.commit()
