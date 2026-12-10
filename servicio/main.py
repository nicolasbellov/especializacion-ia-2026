"""Capa HTTP: contratos, transporte y controles iniciales; sin logica RAG."""
import logging
import time

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from servicio import config, logica, respaldo
from servicio.esquemas import Consulta, Respuesta, RespuestaAgenda, Salud, ErrorRespuesta
from servicio.errores import registrar, error_interno, ruta_segura

app = FastAPI(title="Booking Core AI", version="0.4.0",
              description="Servicio academico de consulta documental y agenda ficticia de solo lectura. No gestiona reservas reales. "
                          "Los errores HTTP de ruta 404 y metodo 405 usan el formato comun codigo/mensaje.")
registrar(app)
ERRORES = {
    422: {"model": ErrorRespuesta, "description": "Entrada invalida."},
    500: {"model": ErrorRespuesta, "description": "Fallo interno sin detalles sensibles."},
    503: {"model": ErrorRespuesta, "description": "Modelo real no disponible; sin respaldo autorizado."},
}
log = logging.getLogger("booking_core_http")
log.setLevel(logging.INFO)
log.propagate = False
if not log.handlers:
    log.addHandler(logging.StreamHandler())


@app.middleware("http")
async def auditoria_http(request: Request, call_next):
    inicio = time.perf_counter()
    # Nunca registrar URL cruda, query, payload, cabeceras ni excepciones.
    ruta = ruta_segura(request)
    try:
        respuesta = await call_next(request)
    except Exception as exc:
        # Responder aqui, antes de ServerErrorMiddleware de Starlette, evita
        # que Uvicorn reciba la excepcion original en este flujo no streaming.
        respuesta = await error_interno(request, exc)
    log.info("ruta=%s estado=%s latencia_ms=%.3f trace_id=%s",
             ruta, respuesta.status_code, (time.perf_counter() - inicio) * 1000,
             respuesta.headers.get("X-Trace-ID", "-"))
    return respuesta


@app.get("/salud", response_model=Salud, tags=["sistema"], summary="Comprobar el servicio",
         responses={500: ERRORES[500], 503: {"description": "Cadena no disponible"}})
def salud():
    """Comprueba prerrequisitos locales, no conectividad ni calidad de Gemini."""
    datos = {"entorno": config.entorno(),
             "modelo": "configurado" if config.modelo_configurado() else "sin clave"}
    try:
        activo, motivo = respaldo.elegir_modelo(logica.modo_actual(), logica.INDICE)
    except respaldo.ModeloNoDisponible as exc:
        return JSONResponse(status_code=503, content={**datos, "estado": "error",
                            "modelo_activo": "ninguno", "motivo": str(exc)})
    return Salud(estado="ok", modelo_activo=activo, **datos)


@app.post("/consulta", response_model=RespuestaAgenda | Respuesta, tags=["consultas"], summary="Consultar el corpus o la agenda ficticia", responses=ERRORES)
def consultar(consulta: Consulta, response: Response):
    """Devuelve respuesta documental, agenda ficticia o abstencion; no ejecuta reservas."""
    resultado = logica.responder(consulta.pregunta)
    response.headers["X-Trace-ID"] = resultado["trace_id"]
    return resultado
