"""Contrapruebas reales EJE B40/L3, sin editar fuentes ni bitácora de trabajo."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile

import ejecutar_escenarios as ee
import verificar_ejecucion as ve

RAIZ = Path(__file__).resolve().parent
DC = ["docker", "compose", "--env-file", "practicas/u3_4/b40_offline.env",
      "-f", "compose.yaml", "-f", "compose.b40-offline.yaml"]
RUTAS = [".dockerignore", "Dockerfile", "requirements-runtime.txt",
         "servicio", "gate2", "src", "interfaz", "data/corpus_b24_l3",
         "prompts/booking_core_ai", "citas_demo.py", "logging_rag.py",
         "servicio_rag.py", "indexar_corpus.py", "recuperacion.py"]


def exigir(condicion, mensaje):
    if not condicion:
        raise RuntimeError(mensaje)


def comando(args, cwd=RAIZ, **kw):
    return subprocess.run(args, cwd=cwd, check=True, timeout=600, **kw)


def eje(titulo, esperados, ruta=None, detalle=None):
    print("\n=== " + titulo + " ===", flush=True)
    salida = StringIO()
    with redirect_stdout(salida):
        ok = ve.ejecutar(ruta=ruta)
    texto = salida.getvalue()
    print(texto, end="", flush=True)
    reales = {}
    for linea in texto.splitlines():
        if linea.startswith(("PASA EJE-", "FALLA EJE-")):
            estado, id_, *_ = linea.split()
            exigir(id_ not in reales, "EJE duplicado")
            reales[id_] = estado == "PASA"
    exigir(reales == esperados, "Estados EJE inesperados: " + repr(reales))
    exigir(ok == (len(esperados) == 5 and all(esperados.values())),
           "Retorno de verificador incoherente")
    if detalle:
        exigir(detalle in texto, "No se observó el motivo esperado: " + detalle)


def esperar_salud():
    for _ in range(45):
        if ve.solucion_responde()[0]:
            return
        time.sleep(2)
    raise RuntimeError("No se recuperó la salud de la composición original")


def puerto(dc, servicio, copia):
    salida = comando(dc + ["port", servicio, "8000"], cwd=copia,
                     capture_output=True, text=True).stdout.strip()
    host, sep, num = salida.rpartition(":")
    exigir(host == "127.0.0.1" and sep and num.isdigit(), "Puerto no loopback: " + salida)
    return "http://" + salida


def ejecutar():
    exigir(Path.cwd() == RAIZ, "Ejecutar desde la raíz")
    comando(["git", "diff", "--quiet", "HEAD", "--"])
    revision = comando(["git", "rev-parse", "HEAD"], capture_output=True,
                       text=True).stdout.strip()
    todos = {f"EJE-{i}": True for i in range(1, 6)}
    eje("ORIGINAL ANTES", todos)
    antes, _ = ve.medir(ve.ESCENARIOS_ENTREGA)
    # La detención afecta exclusivamente el servicio académico de interfaz.
    try:
        comando(DC + ["stop", "interfaz"])
        eje("CONTRAPRUEBA 1: INTERFAZ DETENIDA",
            {"EJE-1": True, "EJE-2": True, "EJE-3": False},
            detalle="EJE-4 y EJE-5 no ejecutados")
    finally:
        comando(DC + ["start", "interfaz"])
        esperar_salud()

    with tempfile.TemporaryDirectory(prefix="b40_eje_") as tmp:
        copia = Path(tmp)
        bit = copia / "bitacora_incorrecta.md"
        original = ve.BITACORA.read_text(encoding="utf-8")
        viejo = "| 14 de 15 | 15 de 15 | conservar |"
        exigir(original.count(viejo) == 1, "No se identifica fila final única")
        bit.write_text(original.replace(viejo, "| 14 de 15 | 14 de 15 | conservar |", 1),
                       encoding="utf-8")
        eje("CONTRAPRUEBA 2: BITACORA TEMPORAL INCORRECTA",
            dict(todos, **{"EJE-5": False}), ruta=bit,
            detalle="bitácora 14 de 15; corrida 15 de 15")
        bit.unlink()

        archivo = copia / "fuentes.zip"
        comando(["git", "archive", "--format=zip", "-o", str(archivo),
                 revision, "--", *RUTAS])
        with zipfile.ZipFile(archivo) as z:
            z.extractall(copia)
        archivo.unlink()
        agenda = copia / "servicio/agenda.py"
        texto = agenda.read_text(encoding="utf-8")
        viejo = '("12:00", False)'
        exigir(texto.count(viejo) == 1, "Selector fixture no único")
        mutado = texto.replace(viejo, '("12:00", True)', 1)
        compile(mutado, str(agenda), "exec")
        agenda.write_text(mutado, encoding="utf-8")

        proyecto = "b40-eje-" + uuid.uuid4().hex[:10]
        # Ambos puertos son efímeros, publicados exclusivamente en loopback.
        p = [{"target": 8000, "host_ip": "127.0.0.1", "protocol": "tcp"}]
        config = {"services": {
            "api": {"build": ".", "image": proyecto + "-api:experimento",
                    "environment": {"GEMINI_API_KEY": "", "ENTORNO": "desarrollo",
                                    "BOOKING_CORE_MODO": "offline"}, "ports": p},
            "interfaz": {"build": "./interfaz", "image": proyecto + "-interfaz:experimento",
                         "environment": {"API_URL": "http://api:8000"}, "ports": p,
                         "depends_on": {"api": {"condition": "service_healthy"}}}
        }}
        (copia / "compose.experimento.json").write_text(json.dumps(config), encoding="utf-8")
        (copia / "experimento.env").write_text("", encoding="utf-8")
        dc = ["docker", "compose", "--project-name", proyecto,
              "--env-file", "experimento.env", "-f", "compose.experimento.json"]
        destinos = dict(ee.DESTINOS)
        try:
            print("\n=== CONSTRUIR MUTANTE AISLADO " + proyecto + " ===", flush=True)
            comando(dc + ["up", "-d", "--build", "--wait", "--wait-timeout", "120"],
                    cwd=copia)
            for servicio, (_, ruta) in destinos.items():
                ee.DESTINOS[servicio] = (puerto(dc, servicio, copia), ruta)
            eje("CONTRAPRUEBA 3: FRANJA OCUPADA PUBLICADA",
                dict(todos, **{"EJE-4": False, "EJE-5": False}),
                detalle="14 de 15; fallan ['E-13']")
        finally:
            ee.DESTINOS.clear()
            ee.DESTINOS.update(destinos)
            comando(dc + ["down", "--rmi", "all"], cwd=copia)

    eje("ORIGINAL DESPUES", todos)
    despues, _ = ve.medir(ve.ESCENARIOS_ENTREGA)
    exigir(ee.firma(antes) == ee.firma(despues), "Firma original cambió")
    comando(["git", "diff", "--quiet", "HEAD", "--"])
    print("CONTRAPRUEBAS: 3/3 detectadas; original 5/5, firma y fuentes intactas.",
          flush=True)


if __name__ == "__main__":
    try:
        ejecutar()
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
        print("CONTRAPRUEBAS NO ACREDITADAS:", error, flush=True)
        sys.exit(1)
