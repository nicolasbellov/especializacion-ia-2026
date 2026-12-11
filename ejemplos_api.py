"""B45/L1: peticiones ficticias, sin respuestas precalculadas."""
from casos import PREGUNTA, PRECIO

EJEMPLOS = [
    dict(id="E-01", titulo="Servicio offline listo", metodo="GET", ruta="/salud"),
    dict(id="E-02", titulo="Cadena real sin clave", metodo="GET", ruta="/salud", escenario="sin_clave"),
    dict(id="E-03", titulo="Configuración de entorno inválida", metodo="GET", ruta="/salud", escenario="entorno_invalido"),
    dict(id="E-04", titulo="Consulta documental fundamentada", metodo="POST", ruta="/consulta", json={"pregunta": PREGUNTA}),
    dict(id="E-05", titulo="Precio real sin evidencia", metodo="POST", ruta="/consulta", json={"pregunta": PRECIO}),
    dict(id="E-06", titulo="Agenda sintética de solo lectura", metodo="POST", ruta="/consulta", json={"pregunta": "¿Qué horas ficticias hay para DEMO-CORTE el 2030-01-15?"}),
    dict(id="E-07", titulo="Pregunta vacía", metodo="POST", ruta="/consulta", json={"pregunta": ""}),
    dict(id="E-08", titulo="Campo adicional no permitido", metodo="POST", ruta="/consulta", json={"pregunta": "hola", "extra": "fixture"}),
    dict(id="E-09", titulo="Cadena real indisponible sin respaldo", metodo="POST", ruta="/consulta", json={"pregunta": PREGUNTA}, escenario="sin_clave"),
    dict(id="E-10", titulo="Modo de servicio inválido", metodo="POST", ruta="/consulta", json={"pregunta": PREGUNTA}, escenario="modo_invalido"),
    dict(id="E-11", titulo="Ruta no registrada", metodo="GET", ruta="/ruta-inexistente", transversal=True),
    dict(id="E-12", titulo="Método no permitido", metodo="GET", ruta="/consulta", transversal=True),
]
