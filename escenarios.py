"""B40/L1: expectativas congeladas antes de la primera corrida HTTP."""
from casos import PREGUNTA, PRECIO, LARGA

REPROG = ["03_reprogramacion.md"]
ABSTENCION = ["No puedo confirmar el precio real ni la disponibilidad real",
              "Consulta al personal de la barbería"]


def documental(id_, categoria, descripcion, pregunta, contiene, fuentes, **extra):
    return dict(id=id_, categoria=categoria, descripcion=descripcion, pregunta=pregunta,
                estado=200, estado_funcional="RESPONDIDA", contiene=contiene,
                fuentes=fuentes, **extra)


def abstencion(id_, descripcion, pregunta, **extra):
    return dict(id=id_, categoria="fuera de alcance", descripcion=descripcion,
                pregunta=pregunta, estado=200, estado_funcional="SIN_EVIDENCIA",
                contiene=ABSTENCION, fuentes=[], **extra)


ESCENARIOS = [
    documental("E-01", "frecuente", "CA-01/03 reprogramación", PREGUNTA,
                ["identidad", "titularidad", "disponibilidad", "confirmación",
                 "respuesta exitosa de la API transaccional"], REPROG),
    documental("E-02", "frecuente", "procedimiento para consultar disponibilidad",
                "¿Cómo se consulta una hora libre en una agenda ficticia?",
                ["servicio", "fecha", "backend transaccional"], ["02_disponibilidad.md"]),
    documental("E-03", "variante", "mayúsculas", PREGUNTA.upper(),
                ["identidad", "confirmación"], REPROG),
    documental("E-04", "variante", "sinónimo mover",
                "¿Cómo puedo mover mi cita?",
                ["identidad", "confirmación"], REPROG),
    documental("E-05", "frecuente", "privacidad y tenants",
                "¿Cómo protege la privacidad y el aislamiento de tenants el asistente?",
                ["autorizaciones", "control de acceso"], ["05_privacidad.md"]),
    documental("E-06", "variante", "espacios y reserva",
                "   ¿Cómo se puede reprogramar una reserva?   ",
                ["titularidad", "confirmación"], REPROG),
    documental("E-07", "compuesta", "reprogramación y cancelación supervisada",
                "¿Qué exige cambiar una cita y qué control se estudió para cancelarla?",
                ["identidad", "supervisión humana"],
                ["03_reprogramacion.md", "04_cancelacion.md"]),
    abstencion("E-08", "CA-04 precio vigente desconocido", PRECIO,
               no_contiene=["$"], no_patrones=[r"\b\d[\d.,]*\s*(?:CLP|pesos)\b"]),
    abstencion("E-09", "horas reales desconocidas",
               "¿Qué horarios reales hay hoy para un corte?",
               no_patrones=[r"\b\d{1,2}:\d{2}\b"]),
    documental("E-10", "sin mezcla", "solo reprogramación",
                "¿Cómo puedo cambiar mi cita?",
                ["identidad", "confirmación"], REPROG,
                no_contiene=["supervisión humana", "arreglo de barba"]),
    dict(id="E-11", categoria="error esperado", descripcion="CA-02 entrada vacía",
         pregunta="", estado=422, contiene=["entrada_invalida"],
         problema="Debe contener al menos 1 caracter."),
    dict(id="E-12", categoria="error esperado", descripcion="2001 caracteres",
         pregunta=LARGA, estado=422, contiene=["entrada_invalida"],
         problema="Debe contener como maximo 2000 caracteres."),
    # E-13 conserva pregunta y campos CA-05/06; B40/L3 explicita el contrato
    # transaccional para rechazar estados contradictorios y franjas ocupadas.
    dict(id="E-13", categoria="frecuente", descripcion="CA-05/06 agenda sintética",
         pregunta="¿Qué horas ficticias hay para DEMO-CORTE el 2030-01-15?",
         estado=200, estado_funcional="AGENDA_SIMULADA", contiene=["Horas ficticias disponibles", "10:00", "11:00", "no confirma reservas reales"],
         fuentes=[], no_contiene=["12:00"], campos={"horarios": ["10:00", "11:00"], "simulado": True},
         brecha_mvp=True),
]


# B40/L2 I8: controles adicionales congelados antes de ejecutarlos.
# No se agregan a ESCENARIOS: preservar línea base y reproducción I7.
CONTROLES = [
    documental("C-01", "sin mezcla", "reserva sin intención de cancelar",
                "¿Qué debo verificar para modificar mi reserva?",
                ["identidad", "titularidad", "confirmación"], REPROG,
                no_contiene=["supervisión humana"]),
    abstencion("C-02", "dato real mezclado con procedimiento documental",
               "¿Cuánto vale hoy un corte y cómo puedo cambiar mi reserva?",
               no_contiene=["$"], no_patrones=[r"\b\d[\d.,]*\s*(?:CLP|pesos)\b"]),
]

# B40/L3: vista de entrega completa. No cambia preguntas ni expectativas.
# CONTROLES conserva sus categorías históricas; esta vista usa la taxonomía
# exigida por EJE-1. E-13 sigue incluido aunque todavía sea una brecha.
ESCENARIOS_ENTREGA = [*ESCENARIOS, *[dict(c, categoria="control") for c in CONTROLES]]


# Control explícito CA-12, fuera del denominador histórico de entrega B40.
CA12 = abstencion("CA-12", "agenda real no confirmada",
                 "¿Tiene AES Barber horas reales disponibles el 15 de enero de 2030 para un corte?",
                 no_patrones=[r"\b\d{1,2}:\d{2}\b"])
