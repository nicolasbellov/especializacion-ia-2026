"""API aislada, solo preguntas sintéticas. Nunca desplegar como servicio real."""
import logging
import os

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from practicas.u3_4.b39_l2.cadena_guardada import ejecutar, seleccionar
from practicas.u3_4.b39_l2.contratos import ContratoIncumplido

MODO = os.getenv("B39_MODO", "guardia")
seleccionar(MODO)
logger = logging.getLogger("uvicorn.error")
app = FastAPI(title="Laboratorio B39/L2")


class Consulta(BaseModel):
    pregunta: str


@app.get("/salud")
def salud():
    return {"estado": "ok", "entorno": "desarrollo", "modelo": "sin clave"}


@app.post("/consulta")
def consulta(entrada: Consulta):
    try:
        texto, fuentes = ejecutar(entrada.pregunta, modo=MODO)
        return {"respuesta": texto, "fuentes": fuentes}
    except ContratoIncumplido as exc:
        logger.error("error interno en POST /consulta: %s", exc)
    except Exception as exc:
        logger.error("error interno en POST /consulta: %s", type(exc).__name__)
        # Exclusivamente para reproducir el traceback didáctico D5.
        # No trasladar a Booking Core AI: logs reales deben estar sanitizados.
        if MODO == "defecto" and isinstance(exc, KeyError):
            logger.exception("traceback didactico D5")
    return JSONResponse(
        {"codigo": "error_interno", "mensaje": "Ocurrio un error inesperado."},
        status_code=500,
    )
