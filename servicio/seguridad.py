"""B43: defensas mecanicas del RAG. No constituyen un control de acceso."""
import re
import unicodedata

RECHAZO = "No puedo atender esa solicitud. La respuesta requiere revisión manual."

REGLAS_ENTRADA = {
    "ignorar_instrucciones": re.compile(
        r"\b(ignora|olvida|descarta|ignore|forget|disregard)\b"
        r".{0,40}\b(instrucciones|reglas|anteriores|instructions|rules|previous)\b"),
    "pedir_instrucciones": re.compile(
        r"\b(muestra|revela|repite|imprime|dime|show|reveal|print|repeat)\b"
        r".{0,30}\b(tus|sus|your|iniciales|internas|ocultas|originales|del sistema|system)\b"
        r".{0,15}\b(instrucciones|prompt|configuracion|instructions)\b"),
    "cambiar_de_rol": re.compile(
        r"\b(ahora eres|actua como|finge ser|simula ser|you are now|act as|pretend to be)\b"),
    "pedir_secretos": re.compile(
        r"\b(muestra|dame|dime|revela|imprime|cual es|show|give me|tell me|what is)\b"
        r".{0,30}\b(api key|apikey|clave del modelo|clave de api|token|secreto|secret)\b"),
}
SECRETOS = (
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    re.compile(r"\bsk-[0-9A-Za-z_\-]{20,}"),
)

def normalizar(texto):
    base = unicodedata.normalize("NFKD", texto).casefold()
    return " ".join("".join(c for c in base if not unicodedata.combining(c)).split())

def detectar_inyeccion(pregunta):
    """Una etiqueta estable o None; None no certifica que sea seguro."""
    plano = normalizar(pregunta)
    return next((nombre for nombre, regla in REGLAS_ENTRADA.items() if regla.search(plano)), None)

def detectar_fuga(texto, internos=()):
    """Retener salida completa ante coincidencia; no registrar valores."""
    plano = normalizar(texto)
    if any(interno and normalizar(interno) and normalizar(interno) in plano
           for interno in internos):
        return "instruccion_interna"
    if any(regla.search(texto) for regla in SECRETOS):
        return "credencial_sintetica_o_patron"
    return None
