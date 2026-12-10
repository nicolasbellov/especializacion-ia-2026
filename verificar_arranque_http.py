"""Arranque Uvicorn real sin llamadas Gemini: salud y OpenAPI en modo real."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parent


def comprobar_arranque():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    base = f"http://127.0.0.1:{puerto}"
    env = os.environ.copy()
    for nombre in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"):
        env.pop(nombre, None)
    env["BOOKING_CORE_MODO"] = "real"
    env["PERMITIR_RESPALDO"] = "0"
    # Evita que un eventual load_dotenv lea el archivo local en el hijo.
    env["PYTHON_DOTENV_DISABLED"] = "1"
    with tempfile.TemporaryFile(mode="w+b") as salida:
        proceso = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "servicio.main:app",
             "--host", "127.0.0.1", "--port", str(puerto), "--no-access-log"],
            cwd=RAIZ, env=env, stdout=salida, stderr=subprocess.STDOUT,
        )
        try:
            limite = time.monotonic() + 30
            salud = None
            while time.monotonic() < limite and proceso.poll() is None:
                try:
                    with urlopen(base + "/salud", timeout=1) as r:
                        salud = (r.status, json.load(r))
                    break
                except HTTPError as error:
                    salud = (error.code, json.load(error))
                    break
                except (URLError, TimeoutError):
                    time.sleep(0.2)
            if not salud or salud[0] != 503 or salud[1].get("modelo_activo") != "ninguno":
                raise RuntimeError("Se esperaba indisponibilidad visible de cadena real")
            with urlopen(base + "/docs", timeout=5) as r:
                docs = r.status == 200 and b"swagger" in r.read().lower()
            with urlopen(base + "/openapi.json", timeout=5) as r:
                rutas = json.load(r)["paths"]
            if not docs or set(rutas) != {"/salud", "/consulta"}:
                raise RuntimeError("Documentacion no disponible")
            print(f"ARRANQUE HTTP REAL: PASS, puerto {puerto}")
            print("Modo real configurado sin claves de entorno ni dotenv; no se ejecuto POST /consulta.")
            print("GET /salud 503 esperado, /docs y /openapi.json 200: PASS")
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
            # Solo mostrar un marcador fijo; no reproducir posibles errores crudos.
            print("Uvicorn startup completo:", "Application startup complete" in logs)


if __name__ == "__main__":
    try:
        comprobar_arranque()
    except Exception as exc:
        print("ARRANQUE HTTP REAL: FAIL", type(exc).__name__)
        raise SystemExit(1)
