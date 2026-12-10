"""B41/L1: registro regenerable de evidencia local, con zonas separadas."""
import datetime
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
import httpx2
import verificar_ejecucion as ve
import ejecutar_escenarios as ee
from escenarios import ESCENARIOS_ENTREGA, CA12

RAIZ = Path(__file__).resolve().parent
REGISTRO = RAIZ / "docs/registro_ejecucion.md"
INICIO = "<!-- AUTO:INICIO -->"
FIN = "<!-- AUTO:FIN -->"
DC = ["docker", "compose", "--env-file", "practicas/u3_4/b40_offline.env",
      "-f", "compose.yaml", "-f", "compose.b40-offline.yaml"]
COMPONENTES = [
    ("Interfaz web", "real", "FastAPI; contenedor y proxy HTTP"),
    ("API REST", "real", "FastAPI y Pydantic"),
    ("Transporte", "real", "HTTP interfaz a API, loopback en el host"),
    ("Orquestación documental", "real", "ServicioRAG, filtro y citas de Gate 2"),
    ("Recuperación", "simulado", "Reglas deterministas, corpus académico ficticio"),
    ("Agenda", "simulado", "Fixture inmutable de solo lectura"),
    ("Trazabilidad", "real", "Identificadores y eventos de aplicación"),
]
PARTE_MANUAL = """## Qué se observó

[COMPLETAR]

## Qué no se probó

[COMPLETAR]

## Siguiente paso

[COMPLETAR]
"""
# Solo se leen archivos públicos/versionados ya incluidos en la imagen.
LECTURA = '''
import hashlib, json, os, platform, sys
from pathlib import Path
def huella(ruta):
    return hashlib.sha256(Path(ruta).read_bytes().replace(b"\\r\\n", b"\\n")).hexdigest()
print(json.dumps({"huellas": {p: huella(p) for p in json.loads(sys.argv[1])},
 "python": platform.python_version(),
 "config_ok": ((os.getenv("BOOKING_CORE_MODO") == "offline"
                    or (os.getenv("BOOKING_CORE_MODO") == "real" and os.getenv("PERMITIR_RESPALDO") == "1"))
               and not os.getenv("GEMINI_API_KEY")
               if sys.argv[2] == "api" else os.getenv("API_URL") == "http://api:8000")}))
'''


def exigir(ok, mensaje):
    if not ok:
        raise RuntimeError(mensaje)


def comando(args, timeout=60):
    r = subprocess.run(args, cwd=RAIZ, capture_output=True, timeout=timeout)
    exigir(r.returncode == 0, "Falló comando " + args[0] + " (salida no publicada)")
    return r.stdout


def estado_git():
    revision = comando(["git", "rev-parse", "HEAD"]).decode().strip()
    cambios = comando(["git", "status", "--porcelain=v1", "-z",
                        "--untracked-files=all", "--no-renames", "--", ".",
                        ":(exclude)docs/registro_ejecucion.md"])
    entradas = [x for x in cambios.split(b"\0") if x]
    nuevos = sum(x.startswith(b"?? ") for x in entradas)
    versionados = len(entradas) - nuevos
    diff = comando(["git", "diff", "--binary", "HEAD", "--", ".",
                    ":(exclude)docs/registro_ejecucion.md"])
    return revision, versionados, nuevos, hashlib.sha256(diff).hexdigest()


def describir_git(estado):
    revision, versionados, nuevos, _ = estado
    texto = "con cambios sin confirmar" if versionados else "sin cambios versionados"
    return f"{revision} ({texto}; {versionados} cambios versionados; {nuevos} archivos no seguidos; registro excluido)"


def huella(datos):
    return hashlib.sha256(datos.replace(b"\r\n", b"\n")).hexdigest()


def archivos_api(revision):
    rutas = comando(["git", "ls-tree", "-r", "--name-only", revision]).decode().splitlines()
    raices = {"requirements-runtime.txt", "citas_demo.py", "logging_rag.py",
              "servicio_rag.py", "indexar_corpus.py", "recuperacion.py"}
    return [p for p in rutas if p in raices
            or (p.startswith(("servicio/", "gate2/", "src/")) and p.endswith(".py"))
            or (p.startswith("data/corpus_b24_l3/") and p.endswith(".md"))
            or p.startswith("prompts/booking_core_ai/")]


def imagenes(revision):
    salida = comando(DC + ["ps", "--format", "json"]).decode().strip()
    exigir(bool(salida), "Composición vacía")
    filas = json.loads(salida) if salida.startswith("[") else [
        json.loads(ln) for ln in salida.splitlines() if ln.strip()]
    exigir(len(filas) == 2 and {f["Service"] for f in filas} == {"api", "interfaz"},
           "Composición académica incompleta")
    salida = []
    for fila in sorted(filas, key=lambda f: f["Service"]):
        servicio = fila["Service"]
        exigir(fila.get("Health") == "healthy", "Contenedor no saludable: " + servicio)
        rutas = ({p: p for p in archivos_api(revision)} if servicio == "api" else
                 {"interfaz/main.py": "interfaz/main.py",
                  "interfaz/requirements.txt": "requirements.txt"})
        esperado = {destino: huella(comando(["git", "show", revision + ":" + origen]))
                    for origen, destino in rutas.items()}
        exigir(bool(esperado), "No hay fuentes versionadas")
        contenedor = fila["ID"]
        identidad = comando(["docker", "inspect", "--format", "{{.Image}}", contenedor]).decode().strip()
        montajes = comando(["docker", "inspect", "--format", "{{len .Mounts}}", contenedor]).decode().strip()
        exigir(montajes == "0", "Contenedor con montajes no previstos")
        datos = json.loads(comando(DC + ["exec", "-T", servicio, "python", "-c", LECTURA,
                                        json.dumps(list(esperado)), servicio]))
        exigir(datos["config_ok"] is True, "Configuración no corresponde al laboratorio offline")
        exigir(datos["huellas"] == esperado, "Archivos de imagen no coinciden con commit: " + servicio)
        salida.append((servicio, fila["Image"], identidad, contenedor, datos["python"], len(esperado)))
    return salida


def modelo_activo():
    with httpx2.Client(base_url=ee.DESTINOS["api"][0], timeout=5, trust_env=False,
                       follow_redirects=False) as cliente:
        r = cliente.get("/salud")
        r.raise_for_status()
        datos = r.json()
    activo = datos.get("modelo_activo")
    exigir(datos.get("modelo") == "sin clave" and activo in ("simulado", "respaldo"),
           "Modelo no acreditable en laboratorio offline")
    return activo


def pruebas(revision):
    # La copia confirmada excluye archivo de registro y cualquier cambio local.
    r = subprocess.run([sys.executable, "verificar_suite_global.py", "--solo-commit"],
                       cwd=RAIZ, capture_output=True, timeout=1500,
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    texto = r.stdout.decode("utf-8", errors="replace")
    exigir(r.returncode == 0 and "SUITE GLOBAL OFFLINE: APROBADA" in texto,
           "Suite global no acreditada; ejecutar su verificador para diagnóstico")
    exigir("copia Git " + revision in texto, "Suite global de otra revisión")
    m = re.search(r"JUnit: (\d+) casos; (\d+) fallos; (\d+) errores; (\d+) omitidos", texto)
    sub = re.search(r"(\d+) subtests passed", texto)
    red = re.search(r"Intentos externos Python bloqueados: (\d+)", texto)
    exigir(m is not None and red is not None, "Resumen automático incompleto")
    total, fallos, errores, omitidos = map(int, m.groups())
    exigir(total > omitidos and not (fallos or errores or int(red.group(1))),
           "Suite global no aprobada")
    return total - omitidos, int(sub.group(1)) if sub else 0, fallos, errores, omitidos, int(red.group(1))


def con_forma_de_secreto(texto):
    return bool(CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto))


def separar(previo):
    exigir(previo.count(INICIO) == previo.count(FIN) == 1, "Marcas ausentes o duplicadas")
    antes, _, resto = previo.partition(INICIO)
    zona, sep, despues = resto.partition(FIN)
    exigir(bool(sep) and FIN not in antes, "Marcas fuera de orden")
    return antes, zona, despues


def armar(zona, previo):
    exigir(INICIO not in zona and FIN not in zona, "Marcas dentro de zona generada")
    if previo:
        antes, _, despues = separar(previo)
    else:
        antes, despues = "# Registro de ejecución\n\n", "\n\n" + PARTE_MANUAL
    return antes + INICIO + "\n" + zona + "\n" + FIN + despues


def guardar(ruta, texto):
    exigir(not con_forma_de_secreto(texto), "El registro tiene forma de secreto: no se escribió")
    # Escritura atómica: no truncar un registro válido si ocurre un error.
    ruta.parent.mkdir(parents=True, exist_ok=True)
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(dir=ruta.parent, delete=False) as f:
            temporal = Path(f.name)
            f.write(texto.encode("utf-8"))
        os.replace(temporal, ruta)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()


def zona_automatica(estado, images, resultados, duracion, test, filas, ca12, activo):
    total, subtests, fallos, errores, omitidos, red = test
    ahora = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")
    lineas = [
        "## Ejecución", "", "| Campo | Valor |", "|---|---|",
        f"| Fecha (UTC) | {ahora} |",
        f"| Commit del código | {describir_git(estado)} |",
        f"| Python (host) | {platform.python_version()} |",
        f"| Docker | {comando(['docker', 'version', '--format', '{{.Server.Version}}']).decode().strip()} |",
        f"| Compose | {comando(['docker', 'compose', 'version', '--short']).decode().strip()} |",
        "| Comando | python registrar_ejecucion.py |",
        "| Composición | compose.yaml + compose.b40-offline.yaml" + (" + compose.b41-respaldo.yaml; permiso explícito |" if activo == "respaldo" else " |"),
        "| Pruebas | Copia Git exacta del commit indicado; no incluye cambios locales ni registro generado |",
        "", "### Imágenes ejecutadas", "",
        "| Servicio | Imagen | ID de imagen | Python | Archivos cotejados | Salud |",
        "|---|---|---|---|---:|---|",
    ]
    for servicio, imagen, identidad, _, version, n in images:
        lineas.append(f"| {servicio} | {imagen} | {identidad} | {version} | {n} | healthy |")
    lineas += [
        "", "Las huellas de los archivos copiados al contenedor coinciden con el commit (CRLF normalizado). No es certificación de todas las capas de imagen.",
        "", "## Componentes", "", "| Componente | Modo | Detalle |", "|---|---|---|",
    ]
    lineas += [f"| {c} | {m} | {d} |" for c, m, d in COMPONENTES]
    detalle = "generador_ensayo; sin invocación Gemini" if activo == "simulado" else "Cadena determinista de respaldo; falta clave de Gemini en este laboratorio"
    lineas.append(f"| Modelo | {activo} | {detalle} |")
    lineas += [
        "", "Gemini real y recuperación vectorial Chroma: no ejecutados en esta cadena HTTP.",
        "", "## Resultados", "",
        f"- Escenarios: {sum(not r['motivos'] for r in resultados)} de {len(resultados)} cumplidos (por la interfaz).",
        f"- Duración de corrida completa: {duracion:.3f} s.",
        f"- Pruebas automáticas: {total} pasan, {fallos} fallan; {subtests} subtests pasan, {errores} errores, {omitidos} omitidos.",
        f"- Intentos externos bloqueados por auditoría Python: {red}. No equivale a aislamiento nativo.",
        f"- Ajustes: {len(filas)} filas, {sum(f['Decisión'] == 'conservar' for f in filas)} conservadas (incluye preparaciones y cambios de alcance).",
        f"- CA-12 adicional: {'pasa' if not ca12['motivos'] else 'falla'}; fuera del denominador de entrega.",
        "", "| Escenario | Categoría | HTTP | Resultado |", "|---|---|---:|---|",
    ]
    for r in resultados:
        veredicto = "pasa" if not r["motivos"] else "; ".join(r["motivos"])
        lineas.append(f"| {r['id']} | {r['categoria']} | {r['estado']} | {veredicto.replace('|', '/')} |")
    return "\n".join(lineas)


def main():
    try:
        previo = REGISTRO.read_bytes().decode("utf-8") if REGISTRO.exists() else ""
        if previo:
            separar(previo)
        exigir(not con_forma_de_secreto(previo), "El registro tiene forma de secreto: no se escribió")
        exigir(not con_forma_de_secreto(str(COMPONENTES)), "Declaración con forma de secreto")
        ok, _ = ve.solucion_responde()
        exigir(ok, "La solución no responde en modo offline: no se escribió")
        activo = modelo_activo()
        estado = estado_git()
        imagenes_antes = imagenes(estado[0])
        filas = ve.filas_de_la_bitacora(ve.BITACORA)
        exigir(ve.bitacora_completa(filas)[0], "Bitácora inválida")
        escenarios = ee.escenarios_respaldo(ESCENARIOS_ENTREGA) if activo == "respaldo" else ESCENARIOS_ENTREGA
        control = ee.escenarios_respaldo([CA12]) if activo == "respaldo" else [CA12]
        rs, duracion = ve.medir(escenarios)
        ca12 = ee.correr("interfaz", control)[0]
        exigir(all(r["estado"] != 0 for r in [*rs, ca12]), "Corrida sin respuesta HTTP")
        print("Midiendo suite global aislada del commit " + estado[0][:7], flush=True)
        test = pruebas(estado[0])
        exigir(estado_git() == estado, "Estado Git cambió durante la medición")
        exigir(imagenes(estado[0]) == imagenes_antes and ve.solucion_responde()[0] and modelo_activo() == activo,
               "Composición cambió durante la medición")
        zona = zona_automatica(estado, imagenes_antes, rs, duracion, test, filas, ca12, activo)
        guardar(REGISTRO, armar(zona, previo))
        print(f"Registro escrito: docs/registro_ejecucion.md; {sum(not r['motivos'] for r in rs)}/{len(rs)} escenarios; {test[0]} pruebas; {test[1]} subtests", flush=True)
        return 0
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.SubprocessError, httpx2.HTTPError) as error:
        # No publicar salida de procesos ni valores detectados.
        print("REGISTRO NO ESCRITO:", str(error) if isinstance(error, RuntimeError) else type(error).__name__, flush=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
