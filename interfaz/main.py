"""Interfaz minima B38/L2. Solo consultas academicas ficticias."""
import json
import os
import urllib.error
import urllib.request

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse

API_URL = os.environ.get("API_URL", "http://api:8000")
app = FastAPI(title="Interfaz Booking Core AI")

PAGINA = """<!doctype html>
<html lang="es">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Booking Core AI</title>
<style>
body {font: 16px system-ui, sans-serif; max-width: 760px; margin: 3rem auto; padding: 0 1rem;}
textarea {box-sizing: border-box; width: 100%; min-height: 5rem; font: inherit;}
button {font: inherit; margin: .7rem 0; padding: .5rem 1rem;}
pre {white-space: pre-wrap; overflow-wrap: anywhere; background: #f2f4f6; padding: 1rem;}
</style>
<h1>Booking Core AI</h1>
<p>Demostración académica offline. No consulta ni modifica reservas reales.
Introduce únicamente preguntas ficticias.</p>
<label for="q">Pregunta</label>
<textarea id="q" placeholder="¿Qué verificaciones se requieren para modificar una cita?"></textarea>
<button id="b" type="button">Preguntar</button>
<p id="estado" role="status"></p>
<pre id="r"></pre>
<script>
document.getElementById("b").addEventListener("click", async () => {
  const boton = document.getElementById("b");
  const estado = document.getElementById("estado");
  const salida = document.getElementById("r");
  boton.disabled = true;
  estado.textContent = "Consultando...";
  salida.textContent = "";
  try {
    const r = await fetch("/preguntar", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({pregunta: document.getElementById("q").value})
    });
    salida.textContent = JSON.stringify(await r.json(), null, 2);
    estado.textContent = "HTTP " + r.status;
  } catch {
    estado.textContent = "No se pudo completar la solicitud.";
  } finally {
    boton.disabled = false;
  }
});
</script>
</html>"""


class SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), SinRedireccion())


def api_no_disponible():
    return JSONResponse({"codigo": "api_no_disponible",
                         "mensaje": "No se pudo contactar a la API."}, status_code=502)


def respuesta_api(r, status):
    datos = json.loads(r.read())
    headers = {}
    trace = r.headers.get("X-Trace-ID")
    if trace:
        headers["X-Trace-ID"] = trace
    return JSONResponse(datos, status_code=status, headers=headers)


@app.exception_handler(RequestValidationError)
async def entrada_invalida(_request, _exc):
    # No reflejar entradas crudas de validacion.
    return JSONResponse({"codigo": "entrada_invalida",
                         "mensaje": "Se espera un objeto JSON."}, status_code=422)


@app.get("/", response_class=HTMLResponse)
def inicio():
    return PAGINA


@app.get("/salud")
def salud():
    # Salud del proceso local, no conectividad del upstream.
    return {"estado": "ok", "api": API_URL}


@app.post("/preguntar")
def preguntar(entrada: dict):
    peticion = urllib.request.Request(
        API_URL + "/consulta",
        data=json.dumps(entrada).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with OPENER.open(peticion, timeout=10) as r:
            return respuesta_api(r, r.status)
    except urllib.error.HTTPError as error:
        with error:
            try:
                return respuesta_api(error, error.code)
            except (ValueError, UnicodeError, OSError):
                return api_no_disponible()
    except (OSError, ValueError, UnicodeError):
        return api_no_disponible()
