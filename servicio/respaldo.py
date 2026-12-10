"""Selección explícita de la cadena; sin inicializar modelos ni acceder a red."""
from servicio import config


class ModeloNoDisponible(Exception):
    """Falta un prerrequisito conocido de la cadena real."""


def motivo_no_disponible(indice):
    if not config.modelo_configurado():
        return "falta la clave de Gemini"
    if (indice / "actualizacion_gate2_pendiente").exists():
        return "indice academico bloqueado"
    if not (indice / "chroma.sqlite3").is_file() or not (indice / "manifiesto_b24_l3.json").is_file():
        return "falta indice vectorial academico"
    return None


def elegir_modelo(modo, indice):
    """Devuelve el modo efectivo; no afirma que las credenciales sean válidas."""
    if modo == "offline":
        return "simulado", None
    if modo != "real":
        raise ValueError("Modo de servicio no reconocido")
    motivo = motivo_no_disponible(indice)
    if motivo is None:
        return "real", None
    if config.respaldo_permitido() and config.entorno() == "desarrollo":
        return "respaldo", motivo
    raise ModeloNoDisponible(motivo)
