"""B36/L1: regresion de excepcion con Uvicorn real, fixture efimero y logs capturados."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from uuid import uuid4

RAIZ = Path(__file__).resolve().parent
HIJO = """
import os
import uvicorn
from servicio import logica
from servicio.main import app
def falla(pregunta):
    raise RuntimeError(os.environ["B36_FIXTURE"])
logica.responder = falla
uvicorn.run(app, host="127.0.0.1", port=int(os.environ["B36_PORT"]), access_log=False)
"""


def peticion(base, ruta, datos=None, *, crudo=None):
    if crudo is not None:
        cuerpo = crudo
    else:
        cuerpo = None if datos is None else json.dumps(datos).encode("utf-8")
    req = Request(base + ruta, data=cuerpo,
                  headers={"Content-Type": "application/json"} if cuerpo is not None else {},
                  method="POST" if cuerpo is not None else "GET")
    try:
        r = urlopen(req, timeout=5)
    except HTTPError as exc:
        r = exc
    with r:
        return r.status, json.load(r), r.headers


def comprobar():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    base = f"http://127.0.0.1:{puerto}"
    marca = "B36_FIXTURE_" + uuid4().hex
    fixture = marca + " /+\u00f1"
    env = os.environ.copy()
    for nombre in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"):
        env.pop(nombre, None)
    env.update(BOOKING_CORE_MODO="offline", PYTHON_DOTENV_DISABLED="1",
               B36_PORT=str(puerto), B36_FIXTURE=fixture)
    respuestas = []
    with tempfile.TemporaryFile(mode="w+b") as salida:
        proceso = subprocess.Popen([sys.executable, "-c", HIJO], cwd=RAIZ, env=env,
                                   stdout=salida, stderr=subprocess.STDOUT)
        try:
            limite = time.monotonic() + 30
            salud = None
            while time.monotonic() < limite and proceso.poll() is None:
                try:
                    salud = peticion(base, "/salud")
                    break
                except (URLError, TimeoutError):
                    time.sleep(0.2)
            if salud is None or salud[:2] != (200, {"estado": "ok"}):
                raise RuntimeError("Sin salud")
            casos = [
                ("/consulta?pregunta=" + quote(fixture, safe=""), {"pregunta": fixture}, 500, "error_interno"),
                ("/consulta", {fixture: fixture}, 422, "entrada_invalida"),
                ("/ruta-" + quote(fixture, safe=""), None, 404, "no_encontrado"),
                ("/consulta", None, 405, "metodo_no_permitido"),
            ]
            for ruta, datos, esperado, codigo in casos:
                estado, cuerpo, headers = peticion(base, ruta, datos)
                if estado != esperado or cuerpo.get("codigo") != codigo:
                    raise RuntimeError("Contrato HTTP inesperado")
                claves = {"codigo", "mensaje", "campos"} if esperado == 422 else {"codigo", "mensaje"}
                if set(cuerpo) != claves:
                    raise RuntimeError("Forma de error inesperada")
                if estado == 405 and "POST" not in headers.get("allow", ""):
                    raise RuntimeError("Falta Allow")
                respuestas.append(json.dumps(cuerpo, ensure_ascii=False))
            print("HTTP real: 500/422/404/405 con formato comun y Allow: PASS")
        finally:
            if proceso.poll() is None:
                proceso.terminate()
                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait(timeout=5)
            salida.seek(0)
            logs = salida.read().decode("utf-8", errors="replace")
    # El prefijo aleatorio ASCII permanece en representaciones URL/JSON del fixture.
    if any(x in logs + "\n".join(respuestas) for x in
           (marca, fixture, quote(fixture, safe=""), json.dumps(fixture)[1:-1])):
        raise RuntimeError("Fixture expuesto")
    if "error interno metodo=POST ruta=/consulta tipo=RuntimeError" not in logs:
        raise RuntimeError("Falta evento de error seguro")
    if "Exception in ASGI application" in logs or "Traceback (most recent call last)" in logs:
        raise RuntimeError("Traza ASGI no controlada")
    print("Registro de tipo/ruta sin fixture ni traza ASGI: PASS")
    print("B36 HTTP REAL: PASS (sin Gemini, sin indice, sin archivos de demo)")


if __name__ == "__main__":
    try:
        comprobar()
    except Exception as exc:
        print("B36 HTTP REAL: FAIL", type(exc).__name__)
        raise SystemExit(1)
