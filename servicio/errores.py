"""Formato comun de errores; nunca copiar input, ctx, msg o detail crudos."""
import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from servicio.esquemas import ErrorRespuesta, CampoInvalido
from servicio.respaldo import ModeloNoDisponible

logger = logging.getLogger("booking_core_http")
RUTAS = {"/salud", "/consulta", "/docs", "/redoc", "/openapi.json"}
METODOS = {"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE", "CONNECT"}
CODIGOS = {
    400: ("peticion_invalida", "No se pudo interpretar la peticion."),
    404: ("no_encontrado", "El recurso solicitado no existe."),
    405: ("metodo_no_permitido", "El metodo no esta permitido para este recurso."),
}
PROBLEMAS = {
    "missing": "Campo obligatorio.",
    "string_type": "Debe ser texto.",
    "string_too_short": "Debe contener al menos 1 caracter.",
    "string_too_long": "Debe contener como maximo 2000 caracteres.",
    "json_invalid": "JSON invalido.",
    "extra_forbidden": "No se admiten campos adicionales.",
    "model_attributes_type": "Se espera un objeto JSON.",
    "model_type": "Se espera un objeto JSON.",
    "dict_type": "Se espera un objeto JSON.",
}


def ruta_segura(request):
    ruta = request.url.path
    return ruta if ruta in RUTAS else "otra"


def metodo_seguro(request):
    return request.method if request.method in METODOS else "otro"


def error(estado, codigo, mensaje, *, campos=None, headers=None):
    contenido = ErrorRespuesta(codigo=codigo, mensaje=mensaje, campos=campos)
    return JSONResponse(status_code=estado,
                        content=contenido.model_dump(exclude_none=True),
                        headers=headers)


async def entrada_invalida(request, exc):
    campos = []
    for e in exc.errors():
        tipo = e.get("type")
        # No incluir nombres arbitrarios de propiedades JSON ni posiciones crudas.
        campo = "pregunta" if tuple(e.get("loc", ())) == ("body", "pregunta") else "cuerpo"
        campos.append(CampoInvalido(campo=campo,
                                     problema=PROBLEMAS.get(tipo, "Valor invalido.")))
    return error(422, "entrada_invalida",
                 "La peticion no cumple el formato esperado.", campos=campos)


async def error_http(request, exc):
    codigo, mensaje = CODIGOS.get(exc.status_code,
                                  (f"http_{exc.status_code}", "No se pudo procesar la peticion."))
    # Conservar Allow requerido por 405, pero solo metodos conocidos.
    headers = None
    if exc.status_code == 405:
        allow = next((v for k, v in (exc.headers or {}).items() if k.lower() == "allow"), "")
        metodos = [m.strip() for m in allow.split(",") if m.strip() in METODOS]
        if metodos:
            headers = {"Allow": ", ".join(metodos)}
    return error(exc.status_code, codigo, mensaje, headers=headers)


async def error_interno(request, exc):
    # Sin str(exc), exc_info ni ruta cruda. Evitar re-lanzamiento al servidor
    # en el middleware de main para errores previos al envio de la respuesta.
    logger.error("error interno metodo=%s ruta=%s tipo=%s",
                 metodo_seguro(request), ruta_segura(request), type(exc).__name__)
    return error(500, "error_interno", "Ocurrio un error inesperado.")


async def modelo_no_disponible(request, exc):
    return error(503, "modelo_no_disponible", "La cadena real no esta disponible; no hay respaldo autorizado.")


def registrar(app):
    app.add_exception_handler(ModeloNoDisponible, modelo_no_disponible)
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(Exception, error_interno)
