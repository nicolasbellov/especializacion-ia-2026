"""Proxy HTTP del laboratorio; no usa el servicio Booking Core AI."""
import json
import urllib.error
import urllib.request

from fastapi import FastAPI
from fastapi.responses import JSONResponse

API_URL = "http://api:8000"
app = FastAPI(title="Interfaz laboratorio B39/L2")
opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))


@app.get("/salud")
def salud():
    return {"estado": "ok", "api": API_URL}


@app.post("/preguntar")
def preguntar(entrada: dict):
    req = urllib.request.Request(
        API_URL + "/consulta", data=json.dumps(entrada).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with opener.open(req, timeout=10) as respuesta:
            return JSONResponse(json.loads(respuesta.read()), status_code=respuesta.status)
    except urllib.error.HTTPError as error:
        with error:
            try:
                return JSONResponse(json.loads(error.read()), status_code=error.code)
            except (ValueError, OSError):
                pass
    except (ValueError, OSError):
        pass
    return JSONResponse({"codigo": "api_no_disponible",
                         "mensaje": "No se pudo contactar a la API."}, status_code=502)
