"""Capa HTTP: contratos, transporte y controles iniciales; sin logica RAG."""
import logging
import time

from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from servicio import logica
from servicio.esquemas import Consulta, Respuesta, Salud

app = FastAPI(title="Booking Core AI", version="0.1.0",
              description="Servicio academico de consulta documental. No gestiona reservas reales.")
log = logging.getLogger("booking_core_http")
log.setLevel(logging.INFO)
log.propagate = False
if not log.handlers:
    log.addHandler(logging.StreamHandler())


@app.middleware("http")
async def auditoria_http(request: Request, call_next):
    inicio = time.perf_counter()
    # Nunca registrar URL cruda, query, payload, cabeceras ni excepciones.
    ruta = request.url.path
    ruta = ruta if ruta in {"/salud", "/consulta", "/docs", "/redoc", "/openapi.json"} else "otra"
    try:
        respuesta = await call_next(request)
    except Exception:
        respuesta = JSONResponse(status_code=500, content={"detail": "Error interno del servicio"})
    log.info("ruta=%s estado=%s latencia_ms=%.3f trace_id=%s",
             ruta, respuesta.status_code, (time.perf_counter() - inicio) * 1000,
             respuesta.headers.get("X-Trace-ID", "-"))
    return respuesta


@app.exception_handler(RequestValidationError)
async def entrada_invalida(request: Request, exc: RequestValidationError):
    # Mantener 422 JSON sin reproducir entradas, ni loc/msg arbitrarios.
    return JSONResponse(status_code=422, content={
        "detail": [{"type": "entrada_invalida", "loc": ["body"],
                    "msg": "Peticion invalida"}]
    })


@app.get("/salud", response_model=Salud, tags=["sistema"], summary="Comprobar el servicio")
def salud():
    """Comprueba el proceso HTTP sin inicializar modelos ni indice."""
    return Salud(estado="ok")


@app.post("/consulta", response_model=Respuesta, tags=["consultas"], summary="Consultar el corpus")
def consultar(consulta: Consulta, response: Response):
    """Devuelve una respuesta documental o abstencion; no ejecuta reservas."""
    resultado = logica.responder(consulta.pregunta)
    response.headers["X-Trace-ID"] = resultado["trace_id"]
    return resultado
