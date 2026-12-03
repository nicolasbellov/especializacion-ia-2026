"""B36/L2: probar el oraculo ante regresion simulada y servidor apagado."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

RAIZ = Path(__file__).resolve().parent
# Mutacion temporal de respuesta HTTP, solo en el proceso hijo.
# Gate2 tambien rechaza blancos: no quitar validaciones reales del repositorio.
HIJO = """
import os
import uvicorn
from fastapi import Request
from fastapi.responses import JSONResponse
from servicio.main import app

@app.middleware("http")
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

uvicorn.run(app, host="127.0.0.1", port=int(os.environ["B36_PORT"]), access_log=False)
"""


def ejecutar(base, env):
    return subprocess.run([sys.executable, "-X", "utf8", "cliente_externo.py", base],
                          cwd=RAIZ, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=120)


def comprobar():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    base = f"http://127.0.0.1:{puerto}"
    env = os.environ.copy()
    for nombre in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS"):
        env.pop(nombre, None)
    env.update(BOOKING_CORE_MODO="offline", PYTHON_DOTENV_DISABLED="1", B36_PORT=str(puerto))
    with tempfile.TemporaryFile(mode="w+b") as salida:
        proceso = subprocess.Popen([sys.executable, "-c", HIJO], cwd=RAIZ, env=env,
                                   stdout=salida, stderr=subprocess.STDOUT)
        try:
            limite = time.monotonic() + 30
            listo = False
            while time.monotonic() < limite and proceso.poll() is None:
                try:
                    with urlopen(base + "/salud", timeout=1) as r:
                        listo = r.status == 200
                    if listo:
                        break
                except (URLError, TimeoutError):
                    time.sleep(0.2)
            if not listo:
                raise RuntimeError("Servidor de regresion no disponible")
            r = ejecutar(base, env)
            fallos = {l.split()[1] for l in r.stdout.splitlines() if l.startswith("FALLA ")}
            pases = {l.split()[1] for l in r.stdout.splitlines() if l.startswith("PASA ")}
            from casos import CASOS
            esperados = {c["id"] for c in CASOS}
            if (r.returncode != 1 or fallos != {"I-02", "I-03"}
                    or pases != esperados - fallos or r.stderr):
                raise RuntimeError("Oraculo no detecto exactamente la mutacion")
            print(r.stdout.rstrip())
            print("MUTACION: PASS (I-02/I-03 detectados; cliente exit 1)")
        finally:
            if proceso.poll() is None:
                proceso.terminate()
                try:
                    proceso.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proceso.kill()
                    proceso.wait(timeout=5)
    r = ejecutar(base, env)
    if r.returncode != 1 or "No se pudo conectar" not in r.stdout or r.stderr:
        raise RuntimeError("Fallo de conexion no controlado")
    print("SERVIDOR APAGADO: PASS (mensaje claro; cliente exit 1)")


if __name__ == "__main__":
    try:
        comprobar()
    except Exception as exc:
        print("CONTROLES NEGATIVOS: FAIL", type(exc).__name__)
        raise SystemExit(1)
