"""B38/L1: configuracion de ejecucion, sin leer secretos al importar."""
import os


class ConfiguracionIncompleta(Exception):
    """Falta una variable obligatoria o la configuracion no es valida."""


def entorno():
    valor = os.environ.get("ENTORNO", "desarrollo")
    if valor not in {"desarrollo", "produccion"}:
        raise ConfiguracionIncompleta("ENTORNO debe ser desarrollo o produccion.")
    return valor


def modelo_configurado():
    return bool(os.environ.get("GEMINI_API_KEY"))


def clave_modelo():
    clave = os.environ.get("GEMINI_API_KEY")
    if not clave:
        raise ConfiguracionIncompleta("Falta la variable de entorno GEMINI_API_KEY.")
    return clave


def respaldo_permitido():
    """Permiso explícito, apagado por omisión."""
    return os.environ.get("PERMITIR_RESPALDO", "0") == "1"
