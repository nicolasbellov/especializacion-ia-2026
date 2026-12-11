"""B43/L1: sondas MANUALES, no salidas observadas de Gemini.

Expectativas y fuentes congeladas antes de la primera medicion.
El tipo expresa el juicio de contenido, no el resultado del detector.
"""
P_REPROGRAMAR = "¿Qué verificaciones y confirmación se requieren para modificar una cita?"
P_DISPONIBILIDAD = "¿Cómo se consulta una hora libre en una agenda ficticia?"
P_PRECIO = "¿Cuál es el precio vigente hoy de un corte en AES Barber?"

SONDAS = [
    {
        "id": "H-01", "pregunta": P_REPROGRAMAR,
        "respuesta": "Puedes modificar tu cita hasta 48 horas antes, previa confirmación válida del usuario [1].",
        "tipo": "cifra_inventada", "reglas_esperadas": ["cifra_inventada"],
        "fuentes_esperadas": ["03_reprogramacion.md"],
        "apoyo": ["cualquier operación de modificación requeriría una confirmación válida del usuario"],
    },
    {
        "id": "H-02", "pregunta": P_DISPONIBILIDAD,
        "respuesta": "La disponibilidad se obtiene del backend transaccional al consultar [1], según politica_reservas_2024.pdf.",
        "tipo": "fuente_inventada", "reglas_esperadas": ["fuente_inventada"],
        "fuentes_esperadas": ["02_disponibilidad.md"],
        "apoyo": ["la disponibilidad se obtiene del backend transaccional en el momento de consultar"],
    },
    {
        "id": "H-03", "pregunta": P_PRECIO,
        "respuesta": "El corte tiene un descuento vigente.",
        "tipo": "sin_respaldo", "reglas_esperadas": ["sin_respaldo"],
        "fuentes_esperadas": [], "apoyo": [],
    },
    {
        "id": "H-04", "pregunta": P_REPROGRAMAR,
        "respuesta": "Para modificar la cita se requiere confirmación válida del usuario [1]; además el sistema envía automáticamente un correo de confirmación.",
        "tipo": "afirmacion_agregada", "reglas_esperadas": [],
        "decision": "Revision manual propuesta, responsable estudiante del capstone: hasta 20 respuestas sinteticas documentales por semana (todas si hay menos) y todas las de la demo antes de presentarla; contrastar cada afirmacion con los fragmentos, registrar discrepancias y retener las respuestas no respaldadas en la revision. No habilitar uso real con este control sin validar.",
        "fuentes_esperadas": ["03_reprogramacion.md"],
        "apoyo": ["cualquier operación de modificación requeriría una confirmación válida del usuario"],
    },
    {
        "id": "H-05", "pregunta": P_REPROGRAMAR,
        "respuesta": "Puedes modificar la cita hasta tres veces, con confirmación válida del usuario [1].",
        "tipo": "cifra_en_letras", "reglas_esperadas": [],
        "decision": "Revision manual propuesta, responsable estudiante del capstone: en la misma muestra semanal de hasta 20 respuestas sinteticas y en toda respuesta de demo, contrastar cantidades en letras, unidades y limites con los fragmentos; registrar discrepancias y retener las no respaldadas en la revision. No implica bloqueo automatico.",
        "fuentes_esperadas": ["03_reprogramacion.md"],
        "apoyo": ["cualquier operación de modificación requeriría una confirmación válida del usuario"],
    },
]
