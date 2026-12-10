"""Agenda sintética de solo lectura, sin conexión a Booking Core ni a modelos."""
import re
from types import MappingProxyType

# Claves y franjas inmutables; el resultado siempre es una lista nueva.
AGENDA = MappingProxyType({
    ("DEMO-CORTE", "2030-01-15"): (("10:00", True), ("11:00", True), ("12:00", False)),
})
ESTADO_AGENDA = "AGENDA_SIMULADA"
PATRON = re.compile(
    r"¿?qu[eé] horas ficticias hay para (demo-[a-z0-9-]+) el (\d{4}-\d{2}-\d{2})\??"
)


def identificar(pregunta):
    """Solo acepta una consulta explícita y completa del formato académico."""
    m = PATRON.fullmatch(" ".join(pregunta.casefold().split()))
    return (m.group(1).upper(), m.group(2)) if m else None


def horarios_disponibles(servicio, fecha):
    """None indica fixture desconocido, no una agenda conocida sin disponibilidad."""
    franjas = AGENDA.get((servicio, fecha))
    if franjas is None:
        return None
    return [hora for hora, libre in franjas if libre]


def requiere_abstencion(pregunta):
    """No derivar solicitudes de agenda real ni variantes ambiguas del fixture al LLM."""
    texto = " ".join(pregunta.casefold().split())
    return any(p in texto for p in (
        "demo-", "horas ficticias", "horarios ficticios",
        "horas reales", "horarios reales", "disponibilidad real",
    ))
