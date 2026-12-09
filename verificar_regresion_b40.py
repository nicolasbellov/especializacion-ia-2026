"""B40/L2 I7: experimento de recuperación demasiado amplia en copia aislada.

No modifica código de trabajo, escenario, imágenes ni contenedores de la base.
Requiere la composición B40 validada levantada y Docker Desktop operativo.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
import zipfile

from ejecutar_escenarios import DESTINOS, correr, firma, imprimir

RAIZ = Path(__file__).resolve().parent
BASE = "3303adff1ca5f49ccffde2a23fe4b461104c1cbf"
ARCHIVO = "servicio/logica.py"
VIEJO = '    if "cancel" in texto and any(p in texto for p in (\n'
NUEVO = '    if "reserva" in texto or "cancel" in texto and any(p in texto for p in (\n'
PRUEBAS = ["tests/parciales", "tests/test_gate2_servicio.py",
           "tests/test_api.py", "tests/test_ejecutar_escenarios_b40.py"]
RUTAS = [".dockerignore", "Dockerfile", "requirements-runtime.txt",
         "servicio", "gate2", "src", "interfaz", "data/corpus_b24_l3",
         "prompts/booking_core_ai", "casos.py", "escenarios.py",
         "ejecutar_escenarios.py", "citas_demo.py", "logging_rag.py",
         "servicio_rag.py", "indexar_corpus.py", "recuperacion.py",
         "gate2_servicio.py", "regresion_http.py", *PRUEBAS]


def exigir(condicion, mensaje):
    if not condicion:
        raise RuntimeError(mensaje)


def comando(args, cwd=RAIZ, **kw):
    return subprocess.run(args, cwd=cwd, check=True, timeout=600, **kw)


def huella(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def comprobar(resultados, fallos):
    exigir(len(resultados) == 13, "Conjunto incompleto")
    exigir(all(r["estado"] == (422 if r["id"] in {"E-11", "E-12"} else 200)
               for r in resultados), "Error de transporte/HTTP, no regresión funcional")
    exigir([r["id"] for r in resultados if r["motivos"]] == fallos,
           "Fallos distintos de la hipótesis")


def ejecutar():
    exigir(Path.cwd() == RAIZ, "Ejecutar desde raíz del repositorio")
    comando(["git", "diff", "--quiet", "HEAD", "--"])
    originales = {p: huella(RAIZ / p) for p in (ARCHIVO, "escenarios.py",
                                                "ejecutar_escenarios.py")}
    print("\n=== BASE ORIGINAL ===", flush=True)
    antes = correr("interfaz")
    imprimir(antes, "interfaz original")
    comprobar(antes, ["E-13"])

    env = os.environ.copy()
    for k in list(env):
        if k.upper().endswith(("_API_KEY", "_TOKEN", "_SECRET", "_PASSWORD")) or k.upper() in {
            "PYTHONPATH", "PYTEST_ADDOPTS", "PYTEST_PLUGINS", "B36_MUTACION_INTERNA"
        }:
            env.pop(k, None)
    env.update(BOOKING_CORE_MODO="offline", ENTORNO="desarrollo",
               PYTHON_DOTENV_DISABLED="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
               PYTHONDONTWRITEBYTECODE="1", GEMINI_API_KEY="")
    proyecto = "b40-i7-" + uuid.uuid4().hex[:10]
    with tempfile.TemporaryDirectory(prefix="booking_b40_i7_") as tmp:
        copia = Path(tmp)
        archivo_zip = copia / "fuentes.zip"
        comando(["git", "archive", "--format=zip", "-o", str(archivo_zip),
                 BASE, "--", *RUTAS])
        with zipfile.ZipFile(archivo_zip) as z:
            z.extractall(copia)
        archivo_zip.unlink()
        for p, digest in originales.items():
            # Git puede normalizar CRLF; comparar texto de la versión efectiva.
            exigir((copia / p).read_text(encoding="utf-8") ==
                   (RAIZ / p).read_text(encoding="utf-8"),
                   f"Copia distinta de base validada: {p}")
        ruta = copia / ARCHIVO
        texto = ruta.read_text(encoding="utf-8")
        exigir(texto.count(VIEJO) == 1, "Selector de mutación no único")
        mutado = texto.replace(VIEJO, NUEVO, 1)
        compile(mutado, ARCHIVO, "exec")
        ruta.write_text(mutado, encoding="utf-8")
        print("\n=== MUTACION: 'reserva' activa cancelación indiscriminadamente ===", flush=True)
        print("Copia aislada; commit base " + BASE, flush=True)
        print("\n=== REGRESION FOCAL SOBRE MUTANTE ===", flush=True)
        comando([sys.executable, "-m", "pytest", *PRUEBAS, "-q",
                 "-p", "no:cacheprovider"], cwd=copia, env=env)

        # Misma construcción y dependencia de salud, con nombres/puertos propios.
        # API solo en la red del proyecto; interfaz publicada en loopback efímero.
        config = {"services": {
            "api": {"build": ".", "image": proyecto + "-api:experimento",
                    "environment": {"GEMINI_API_KEY": "", "ENTORNO": "desarrollo",
                                    "BOOKING_CORE_MODO": "offline"}},
            "interfaz": {"build": "./interfaz", "image": proyecto + "-interfaz:experimento",
                         "environment": {"API_URL": "http://api:8000"},
                         "ports": [{"target": 8000, "host_ip": "127.0.0.1",
                                    "protocol": "tcp"}],
                         "depends_on": {"api": {"condition": "service_healthy"}}}
        }}
        (copia / "compose.experimento.json").write_text(json.dumps(config), encoding="utf-8")
        (copia / "experimento.env").write_text("", encoding="utf-8")
        dc = ["docker", "compose", "--project-name", proyecto,
              "--env-file", "experimento.env", "-f", "compose.experimento.json"]
        destino_original = DESTINOS["interfaz"]
        try:
            print("\n=== CONSTRUIR STACK AISLADO " + proyecto + " ===", flush=True)
            comando(dc + ["up", "-d", "--build", "--wait", "--wait-timeout", "120"], cwd=copia)
            puerto = comando(dc + ["port", "interfaz", "8000"], cwd=copia,
                             capture_output=True, text=True).stdout.strip()
            host, separador, numero = puerto.rpartition(":")
            exigir(host == "127.0.0.1" and separador and numero.isdigit(),
                   "Puerto aislado no válido: " + puerto)
            DESTINOS["interfaz"] = ("http://" + puerto, "/preguntar")
            print("\n=== E2E MUTANTE POR INTERFAZ AISLADA ===", flush=True)
            despues = correr("interfaz")
            imprimir(despues, "interfaz mutante")
            comprobar(despues, ["E-06", "E-13"])
            exigir(despues[5]["motivos"] ==
                   ["fuentes distintas de ['03_reprogramacion.md'] o duplicadas"],
                   "E-06 no presenta la regresión de fuente prevista")
            cambios = [a["id"] for a, b in zip(antes, despues) if firma([a]) != firma([b])]
            exigir(cambios == ["E-06"], "Cambios inesperados de respuesta: " + str(cambios))
        finally:
            DESTINOS["interfaz"] = destino_original
            print("\n=== ELIMINAR SOLO STACK E IMAGENES DEL EXPERIMENTO ===", flush=True)
            comando(dc + ["down", "--rmi", "all"], cwd=copia)

    print("\n=== REVALIDAR ORIGINAL INTACTO ===", flush=True)
    restaurado = correr("interfaz")
    imprimir(restaurado, "interfaz original")
    comprobar(restaurado, ["E-13"])
    exigir(firma(antes) == firma(restaurado), "Original cambió durante el experimento")
    exigir(all(huella(RAIZ / p) == digest for p, digest in originales.items()),
           "Archivos originales cambiados")
    comando(["git", "diff", "--quiet", "HEAD", "--"])
    print("EXPERIMENTO CONFIRMADO: 12/12 -> 11/12 -> 12/12; "
          "firma original y fuentes intactas; cambio descartado.", flush=True)


if __name__ == "__main__":
    try:
        ejecutar()
    except (RuntimeError, OSError, subprocess.SubprocessError, ValueError) as error:
        print("EXPERIMENTO NO ACREDITADO:", error, flush=True)
        sys.exit(2)
