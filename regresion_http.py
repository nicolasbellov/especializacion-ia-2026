"""Fixture de regresion compartido exclusivamente por pruebas B36."""
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse

async def regresion_sintetica(request: Request, call_next):
    if request.method == "POST" and request.url.path == "/consulta":
        try:
            d = await request.json()
        except (ValueError, UnicodeError):
            d = None
        if isinstance(d, dict) and set(d) == {"pregunta"} and isinstance(d["pregunta"], str) and not d["pregunta"].strip():
            return JSONResponse({"estado": "SIN_EVIDENCIA", "respuesta": "Fixture de regresion",
                                 "fuentes": [], "trace_id": "gate2-mutacion", "modo": "offline"},
                                headers={"X-Trace-ID": "gate2-mutacion"})
    return await call_next(request)


def app_mutada(app):
    return BaseHTTPMiddleware(app, dispatch=regresion_sintetica)
