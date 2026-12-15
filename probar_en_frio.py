"""B44/L3: prueba en frío Python de cinco pasos, desde el README del clon.

No Docker, Gemini ni índice real. Instalar dependencias sí necesita acceso
a paquetes. Solo se ejecutan comandos reconocidos, sin shell ni eval.
"""
import argparse
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from urllib.error import URLError

from contar_friccion import normal
from verificar_readme import CERCA, SECCIONES, bloques, comando_pruebas
from verificar_suite_global import GUARDIA

RAIZ = Path(__file__).resolve().parent
PUERTO = 8000
BASE = "http://127.0.0.1:8000"
PREGUNTA = "¿Qué verificaciones y confirmación se requieren para modificar una cita?"
INSTALACION = (
    "python -m venv .venv",
    "python -m pip install -r requirements-dev.txt",
    "python -m pip check",
)
ARRANQUE = "python -m uvicorn servicio.main:app --host 127.0.0.1 --port 8000 --no-access-log"


def cuerpo_preciso(texto, clave):
    """Cuerpo de la única sección cuyo título empieza por su nombre canónico.

    Buscar la clave en cualquier parte del título devolvía la primera
    coincidencia: «Manual de instalación y operación» ocultaba «Instalación
    para desarrollo» y FRIO-2 fallaba con un README correcto. Aquí el título
    debe comenzar por SECCIONES[clave]; sin sección, o con varias candidatas,
    no se adivina y el paso falla.
    """
    canonico = re.escape(normal(SECCIONES[clave])) + r"(?!\w)"
    mascara = CERCA.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), texto)
    titulos = list(re.finditer(r"(?m)^#{1,3} +(.+)$", mascara))
    cuerpos = [texto[m.end():titulos[i+1].start() if i+1 < len(titulos) else len(texto)]
               for i, m in enumerate(titulos) if re.match(canonico, normal(m.group(1)))]
    return cuerpos[0] if len(cuerpos) == 1 else ""


def lineas_de_codigo(texto, clave, contiene=None):
    for bloque in bloques(cuerpo_preciso(texto, clave)):
        if contiene is None or any(contiene in l for l in bloque):
            return bloque
    return []


def carpeta_scripts(venv):
    return venv / ("Scripts" if os.name == "nt" else "bin")


def interprete(venv):
    return carpeta_scripts(venv) / ("python.exe" if os.name == "nt" else "python")


def entorno_limpio(base):
    permitidas = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC",
                  "PATHEXT", "OS", "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE",
                  "PROCESSOR_ARCHITEW6432", "LANG", "LC_ALL"}
    env = {k: v for k, v in os.environ.items() if k.upper() in permitidas}
    hogar, scratch = base / "hogar", base / "tmp"
    hogar.mkdir()
    scratch.mkdir()
    env.update(HOME=str(hogar), USERPROFILE=str(hogar), APPDATA=str(hogar),
               LOCALAPPDATA=str(hogar), XDG_CONFIG_HOME=str(hogar),
               XDG_CACHE_HOME=str(hogar), TEMP=str(scratch), TMP=str(scratch),
               TMPDIR=str(scratch), PYTHONUTF8="1", PYTHONNOUSERSITE="1",
               PYTHON_DOTENV_DISABLED="1", BOOKING_CORE_MODO="offline",
               ENTORNO="desarrollo", PERMITIR_RESPALDO="0",
               ANONYMIZED_TELEMETRY="False", LANGSMITH_TRACING="false",
               LANGCHAIN_TRACING_V2="false", DO_NOT_TRACK="1",
               PIP_DISABLE_PIP_VERSION_CHECK="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    return env


def ejecutar(orden, carpeta, entorno, timeout=1500):
    return subprocess.run(orden, cwd=carpeta, env=entorno, timeout=timeout)


def puerto_libre():
    with socket.socket() as s:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            s.bind(("127.0.0.1", PUERTO))
            return True
        except OSError:
            return False


def pedir(ruta, cuerpo=None):
    datos = None if cuerpo is None else json.dumps(cuerpo).encode("utf-8")
    req = urllib.request.Request(BASE + ruta, data=datos,
                                 headers={"Content-Type": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=5) as r:
        return r.status, json.load(r), r.headers.get("X-Trace-ID")


def esperar_salud(proceso):
    limite = time.monotonic() + 30
    while proceso.poll() is None and time.monotonic() < limite:
        try:
            status, datos, _ = pedir("/salud")
            if status == 200:
                return datos
        except (URLError, OSError, ValueError):
            pass
        time.sleep(.25)
    return None


def detener(proceso):
    if proceso.poll() is None:
        proceso.terminate()
        try:
            proceso.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proceso.kill()
            proceso.wait(timeout=10)


def paso(resultados, id_, nombre, ok, evidencia):
    resultados.append(bool(ok))
    print(f"{'PASA ' if ok else 'FALLA'} FRIO-{id_} {nombre} -> {evidencia}", flush=True)
    return ok


def git(carpeta, *args):
    return subprocess.check_output(["git", "-C", str(carpeta), *args],
                                   text=True, encoding="utf-8", errors="replace", timeout=120).strip()


def recorrido(resultados, origen=RAIZ, revision=None):
    with tempfile.TemporaryDirectory(prefix="b44_frio_") as tmp:
        base = Path(tmp)
        clon = base / "proyecto"
        try:
            subprocess.run(["git", "clone", "--quiet", "--no-local", str(origen), str(clon)],
                           check=True, timeout=180)
            if revision:
                git(clon, "checkout", "--detach", revision)
            head = git(clon, "rev-parse", "HEAD")
            esperado = git(origen, "rev-parse", revision or "HEAD")
            archivos = git(clon, "ls-files").splitlines()
            limpio = not git(clon, "status", "--porcelain")
            ok = head == esperado and bool(archivos) and limpio and not any(
                (clon / n).exists() for n in (".env", "vectorstore", ".venv"))
            texto = (clon / "README.md").read_text(encoding="utf-8")
        except (OSError, subprocess.SubprocessError, ValueError):
            paso(resultados, 1, "clon limpio", False, "no se pudo obtener copia Git")
            return
        if not paso(resultados, 1, "clon limpio", ok, f"{len(archivos)} archivos; commit {head}"):
            return

        pasos = lineas_de_codigo(texto, "instalacion", "venv")
        if tuple(pasos) != INSTALACION:
            paso(resultados, 2, "instalacion", False, "comandos ausentes o no admitidos en README del clon")
            return
        env = entorno_limpio(base)
        venv = clon / ".venv"
        py = interprete(venv)
        for i, orden in enumerate(pasos):
            # La secuencia se toma del README y se interpreta sin shell.
            argv = [sys.executable if i == 0 else str(py), *orden.split()[1:]]
            proc = ejecutar(argv, clon, env)
            if proc.returncode != 0:
                paso(resultados, 2, "instalacion", False, f"comando {i+1} exit {proc.returncode}")
                return
        if not paso(resultados, 2, "instalacion", py.is_file(),
                    f"{len(pasos)} comandos del README, venv nuevo"):
            return

        prueba = comando_pruebas(texto)
        if prueba is None:
            paso(resultados, 3, "pruebas", False, "comando de suite offline ausente")
            return
        proc = ejecutar([str(py), *prueba.split()[1:]], clon, env)
        if not paso(resultados, 3, "pruebas", proc.returncode == 0, f"suite offline exit {proc.returncode}"):
            return

        arranque = lineas_de_codigo(texto, "arrancar", "uvicorn")
        if arranque != [ARRANQUE]:
            paso(resultados, 4, "arranque", False, "comando de API ausente o no admitido")
            return
        if not puerto_libre():
            paso(resultados, 4, "arranque", False, "puerto 8000 ocupado; no se detiene ningun servicio")
            return
        guardia = base / "guardia"
        guardia.mkdir()
        (guardia / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        bloqueo = base / "red_bloqueada.txt"
        env.update(PYTHONPATH=str(guardia), B40_RED_BLOQUEADA=str(bloqueo))
        ejecutar([str(py), "-c", "import sitecustomize; assert sitecustomize.ACTIVA"], clon, env, 30).check_returncode()
        with tempfile.TemporaryFile() as salida:
            servidor = subprocess.Popen([str(py), *arranque[0].split()[1:]], cwd=clon,
                                        env=env, stdout=salida, stderr=subprocess.STDOUT)
            try:
                salud = esperar_salud(servidor)
                ok = (salud == {"estado": "ok", "modelo_activo": "simulado",
                                "entorno": "desarrollo", "modelo": "sin clave"}
                      and servidor.poll() is None)
                if not paso(resultados, 4, "arranque", ok, "salud offline esperada" if ok else "salud ausente o inesperada"):
                    return
                try:
                    status, datos, traza = pedir("/consulta", {"pregunta": PREGUNTA})
                    ok = consulta_valida(status, datos, traza)
                except (OSError, ValueError, TypeError):
                    ok = False
                intentos = len(bloqueo.read_text(encoding="utf-8").splitlines()) if bloqueo.exists() else 0
                paso(resultados, 5, "consulta", ok and intentos == 0,
                     f"contrato documental {'valido' if ok else 'invalido'}; intentos externos Python: {intentos}")
            finally:
                detener(servidor)


def consulta_valida(status, datos, traza):
    return (status == 200 and isinstance(datos, dict)
            and datos.get("estado") == "RESPONDIDA" and datos.get("modo") == "offline"
            and datos.get("fuentes") == ["03_reprogramacion.md"]
            and isinstance(traza, str) and bool(traza.strip()) and datos.get("trace_id") == traza
            and isinstance(datos.get("respuesta"), str)
            and all(x in datos["respuesta"].casefold() for x in ("identidad", "confirmación")))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--revision", help="Commit anterior para control negativo")
    a = p.parse_args(argv)
    resultados = []
    try:
        recorrido(resultados, revision=a.revision)
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as e:
        if len(resultados) < 5:
            paso(resultados, len(resultados)+1, "ejecucion", False, type(e).__name__)
        else:
            print("Fallo de limpieza:", type(e).__name__)
            return 1
    print(f"\n{sum(resultados)} de 5 pasos cumplidos; {len(resultados)} ejecutados")
    return 0 if len(resultados) == 5 and all(resultados) else 1


if __name__ == "__main__":
    sys.exit(main())
