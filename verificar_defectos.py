"""B39/L3: mutaciones aisladas, detección mediante resultados JUnit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

RAIZ = Path(__file__).resolve().parent
MANIFIESTO = Path("practicas/u3_4/b39_mutaciones.json")
# Lista cerrada de fuentes/fixtures académicos requeridos por las pruebas.
ARCHIVOS = (
    "citas_demo.py", "logging_rag.py", "servicio_rag.py", "indexar_corpus.py",
    "servicio/__init__.py", "servicio/config.py", "servicio/logica.py", "servicio/agenda.py", "servicio/respaldo.py",
    "gate2/__init__.py", "gate2/servicio.py", "gate2/prompt.py", "gate2/medicion.py",
    "gate2/indice.py", "gate2/supervision.py",
    "src/mitigacion_inyeccion_b31_booking_core.py",
    "src/versionado_supervision_b32.py", "src/rag_b24_booking_core.py",
    "prompts/booking_core_ai/registro_gate2.json",
    "prompts/booking_core_ai/sistema_gate2_v3.txt",
    "prompts/booking_core_ai/sistema_b40_offline_v4.txt",
    "data/corpus_b24_l3/03_reprogramacion.md",
    "data/corpus_b24_l3/04_cancelacion.md",
)
# Audit hook impide conexiones y resolución DNS en Python; sin plugins externos.
RUNNER = """
import sys
def bloquear(evento, args):
    if evento in {'socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname',
                  'socket.gethostbyaddr', 'socket.sendto', 'socket.sendmsg'}:
        raise RuntimeError('B39: red prohibida en prueba parcial')
sys.addaudithook(bloquear)
import pytest
raise SystemExit(pytest.main(sys.argv[1:]))
"""


def cargar():
    if Path.cwd() != RAIZ:
        raise ValueError("Ejecutar desde raíz del repositorio")
    return json.loads(MANIFIESTO.read_text(encoding="utf-8"))


def ejecutar_pytest(raiz, pruebas, clave=False):
    env = os.environ.copy()
    for k in list(env):
        if k.upper().endswith(("_API_KEY", "_TOKEN", "_SECRET", "_PASSWORD")) or k.upper() in {"PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"}:
            env.pop(k, None)
    env.update(PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHON_DOTENV_DISABLED="1",
               BOOKING_CORE_MODO="offline", PYTHONDONTWRITEBYTECODE="1")
    if clave:
        env["GEMINI_API_KEY"] = "clave-ficticia-b39-sin-validez"
    with tempfile.TemporaryDirectory(prefix="b39_junit_") as tmp:
        xml = Path(tmp) / "resultado.xml"
        p = subprocess.run(
            [sys.executable, "-c", RUNNER, *pruebas, "-q", "--tb=short",
             "--junitxml", str(xml), "-p", "no:cacheprovider"],
            cwd=raiz, env=env, text=True, encoding="utf-8", errors="replace",
            capture_output=True, timeout=180,
        )
        if not xml.is_file() or p.returncode not in (0, 1):
            raise RuntimeError(f"pytest infraestructura exit={p.returncode}\n{p.stdout}\n{p.stderr}")
        casos = list(ET.parse(xml).iter("testcase"))
        if not casos or any(c.find("error") is not None or c.find("skipped") is not None for c in casos):
            raise RuntimeError(f"Suite incompleta, errores o skips\n{p.stdout}")
        fallos = [c.attrib["name"] for c in casos if c.find("failure") is not None]
        if bool(fallos) != (p.returncode == 1):
            raise RuntimeError("Inconsistencia código de salida / JUnit")
        return len(casos), fallos


def huellas(rutas):
    return {p: hashlib.sha256((RAIZ / p).read_bytes()).hexdigest() for p in rutas}


def mutar(m, rutas):
    archivo, viejo, nuevo, prueba = (m[k] for k in ("archivo", "viejo", "nuevo", "prueba"))
    if archivo not in ARCHIVOS or prueba not in rutas or not prueba.startswith("tests/parciales/test_"):
        raise ValueError("Ruta fuera de lista permitida")
    texto = (RAIZ / archivo).read_text(encoding="utf-8")
    if texto.count(viejo) != 1 or viejo == nuevo:
        raise ValueError(f"{m['id']}: se exige un cambio único")
    # Rechazar errores de sintaxis antes de contabilizar detección.
    cambiado = texto.replace(viejo, nuevo, 1)
    compile(cambiado, archivo, "exec")
    with tempfile.TemporaryDirectory(prefix="b39_mutacion_") as tmp:
        copia = Path(tmp)
        for rel in rutas:
            fuente = RAIZ / rel
            destino = copia / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fuente, destino)
        (copia / archivo).write_text(cambiado, encoding="utf-8")
        n, fallos = ejecutar_pytest(copia, [prueba])
    print(f"{m['id']}: {'DETECTADO' if fallos else 'NO DETECTADO'}; {len(fallos)}/{n} fallos; {prueba}", flush=True)
    for f in fallos:
        print("  " + f, flush=True)
    return bool(fallos)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--all", action="store_true")
    grupo.add_argument("--extra", action="store_true")
    grupo.add_argument("--completo", action="store_true", help="12 defectos y extra en una corrida")
    p.add_argument("argumentos", nargs="*")
    args = p.parse_args()
    datos = cargar()
    pruebas = [m["prueba"] for m in datos["defectos"]]
    rutas = list(dict.fromkeys([*ARCHIVOS, *pruebas]))
    antes = huellas(rutas)
    if args.argumentos:
        if len(args.argumentos) != 4 or args.all or args.extra or args.completo:
            p.error("ARCHIVO TEXTO_ACTUAL TEXTO_NUEVO PRUEBA")
        archivo, viejo, nuevo, prueba = args.argumentos
        mutaciones = [dict(id="manual", archivo=archivo, viejo=viejo, nuevo=nuevo, prueba=prueba)]
    else:
        mutaciones = [datos["extra"]] if args.extra else datos["defectos"]
        if args.completo:
            mutaciones = [*mutaciones, datos["extra"]]
    n, fallos = ejecutar_pytest(RAIZ, pruebas)
    print(f"BASE: {n-len(fallos)}/{n} PASS", flush=True)
    if fallos:
        print("ERROR: base no pasa; no se acreditan defectos")
        return 2
    ok = sum(mutar(m, rutas) for m in mutaciones)
    intacto = huellas(rutas) == antes
    n, fallos = ejecutar_pytest(RAIZ, pruebas)
    print(f"REVERSION: {n-len(fallos)}/{n} PASS; fuentes intactas: {intacto}")
    print(f"Defectos detectados: {ok}/{len(mutaciones)}")
    return 0 if ok == len(mutaciones) and intacto and not fallos else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired, SyntaxError) as error:
        print(f"ERROR infraestructura: {error}")
        sys.exit(2)
