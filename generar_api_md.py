"""B45/L1: referencia reproducible de la API HTTP principal.

Uso: python generar_api_md.py [--comprobar]
La ejecución de ejemplos ocurre en un proceso hijo sin credenciales,
sin dotenv y con la guardia Python B40. No se levanta un servidor.
"""
import argparse
from collections import defaultdict
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from unittest.mock import patch

from ejemplos_api import EJEMPLOS
from probar_en_frio import entorno_limpio
from verificar_suite_global import GUARDIA

RAIZ = Path(__file__).resolve().parent
SALIDA = RAIZ / "docs/api.md"
BASE = "http://127.0.0.1:8000"
METODOS = {"get", "post", "put", "patch", "delete", "options", "head", "trace"}
ESCENARIOS = {
    "offline": ({}, "Offline, desarrollo, sin clave, respaldo deshabilitado."),
    "sin_clave": ({"BOOKING_CORE_MODO": "real"}, "Modo real solicitado sin clave y sin respaldo. Falla antes de inicializar un proveedor."),
    "entorno_invalido": ({"ENTORNO": "invalido"}, "Contraprueba controlada: configuración ENTORNO inválida. Solo laboratorio."),
    "modo_invalido": ({"BOOKING_CORE_MODO": "invalido"}, "Contraprueba controlada: modo inválido. Solo laboratorio."),
}
CONFIG_BASE = {"BOOKING_CORE_MODO": "offline", "ENTORNO": "desarrollo",
               "PERMITIR_RESPALDO": "0", "PYTHON_DOTENV_DISABLED": "1"}


class ErrorDocumentacion(Exception):
    pass


def regla(esquema):
    partes = []
    if "minLength" in esquema and "maxLength" in esquema:
        partes.append(f"{esquema['minLength']} a {esquema['maxLength']} caracteres")
    else:
        for k, etiqueta in (("minLength", "mínimo"), ("maxLength", "máximo")):
            if k in esquema:
                partes.append(f"{etiqueta} {esquema[k]} caracteres")
    if "pattern" in esquema:
        partes.append(f"formato \x60{esquema['pattern']}\x60")
    if "enum" in esquema:
        partes.append("valores: " + ", ".join(json.dumps(x, ensure_ascii=False) for x in esquema["enum"]))
    if "const" in esquema:
        partes.append("valor: " + json.dumps(esquema["const"], ensure_ascii=False))
    return ", ".join(partes) or "sin restriccion"


def esquema_de(spec, ref):
    if not ref.startswith("#/components/schemas/"):
        raise ErrorDocumentacion("Referencia OpenAPI no admitida")
    return spec["components"]["schemas"][ref.rsplit("/", 1)[1]]


def tipo(e):
    if "$ref" in e:
        return e["$ref"].rsplit("/", 1)[1]
    if "anyOf" in e or "oneOf" in e:
        return " o ".join(tipo(x) for x in e.get("anyOf", e.get("oneOf", [])))
    if e.get("type") == "array":
        return "array de " + tipo(e.get("items", {}))
    return e.get("type", "no especificado")


def tabla_campos(e):
    requeridos = set(e.get("required", []))
    lineas = ["| Campo | Tipo | Obligatorio | Regla | Descripción |",
              "|---|---|---|---|---|"]
    for n, campo in e.get("properties", {}).items():
        columnas = [f"\x60{n}\x60", tipo(campo), "sí" if n in requeridos else "no",
                    regla(campo), campo.get("description", "—")]
        lineas.append("| " + " | ".join(str(x).replace("|", r"\|").replace("\n", " ") for x in columnas) + " |")
    if e.get("additionalProperties") is False:
        lineas += ["", "No admite propiedades adicionales."]
    return lineas + [""]


def curl(ej):
    orden = f"curl -s -i -X {ej['metodo']} {BASE}{ej['ruta']}"
    if "json" in ej:
        cuerpo = json.dumps(ej["json"], ensure_ascii=False)
        orden += ' -H "Content-Type: application/json" -d ' + shlex.quote(cuerpo)
    return orden


def operaciones(spec):
    return {(metodo.upper(), ruta): op
            for ruta, ms in spec["paths"].items() for metodo, op in ms.items()
            if metodo.lower() in METODOS}


def ruta_de(ruta, spec):
    if ruta in spec["paths"]:
        return ruta
    coincidencias = []
    for plantilla in spec["paths"]:
        patron = re.sub(r"\\\{[^{}]+\\\}", "[^/]+", re.escape(plantilla))
        if re.fullmatch(patron, ruta):
            coincidencias.append(plantilla)
    return coincidencias[0] if len(coincidencias) == 1 else ruta


def sin_ejemplos(spec, ejemplos=None):
    ejemplos = EJEMPLOS if ejemplos is None else ejemplos
    cubiertas = {(e["metodo"], ruta_de(e["ruta"], spec)) for e in ejemplos
                 if not e.get("transversal")}
    return [f"{m} {r}" for m, r in operaciones(spec) if (m, r) not in cubiertas]


def normalizar_respuesta(r):
    cuerpo = r.json()
    if not isinstance(cuerpo, dict):
        raise ErrorDocumentacion("La respuesta no es un objeto JSON")
    cabeceras = {"Content-Type": r.headers.get("content-type", "")}
    if cabeceras["Content-Type"].split(";")[0].strip() != "application/json":
        raise ErrorDocumentacion("Tipo de respuesta no JSON")
    traza = r.headers.get("X-Trace-ID")
    if "trace_id" in cuerpo or traza is not None:
        if not isinstance(traza, str) or not traza or cuerpo.get("trace_id") != traza:
            raise ErrorDocumentacion("Traza ausente o no correlacionada")
        patron = r"(gate2-)[0-9a-f]{16}|(agenda-)[0-9a-f]{32}"
        m = re.fullmatch(patron, traza)
        if not m:
            raise ErrorDocumentacion("Formato de traza no reconocido")
        estable = (m.group(1) or m.group(2)) + "<variable>"
        cuerpo["trace_id"] = estable
        cabeceras["X-Trace-ID"] = estable
    if "allow" in r.headers:
        cabeceras["Allow"] = r.headers["allow"]
    return r.status_code, cuerpo, cabeceras


def ejecutar(cliente, ej):
    opciones, _ = ESCENARIOS[ej.get("escenario", "offline")]
    # El proceso hijo no recibe claves ni índices del usuario; tampoco dotenv.
    with patch.dict(os.environ, {**CONFIG_BASE, **opciones}):
        kwargs = {"json": ej["json"]} if "json" in ej else {}
        return normalizar_respuesta(cliente.request(ej["metodo"], ej["ruta"], **kwargs))


def seccion_ejemplo(ej, resultado):
    estado, cuerpo, cabeceras = resultado
    _, contexto = ESCENARIOS[ej.get("escenario", "offline")]
    return [f"#### {ej['id']} · {ej['titulo']}", "", contexto, "",
            "~~~bash", curl(ej), "~~~", "",
            f"Respuesta: HTTP **{estado}**.", "", "Cabeceras relevantes:", "",
            "~~~json", json.dumps(cabeceras, ensure_ascii=False, indent=2), "~~~", "",
            "Cuerpo:", "", "~~~json", json.dumps(cuerpo, ensure_ascii=False, indent=2),
            "~~~", ""]


def renderizar(app, ejemplos=None):
    from fastapi.testclient import TestClient

    ejemplos = EJEMPLOS if ejemplos is None else ejemplos
    spec = app.openapi()
    ops = operaciones(spec)
    faltan = sin_ejemplos(spec, ejemplos)
    if faltan:
        raise ErrorDocumentacion("sin ejemplos: " + ", ".join(faltan))
    ids = [e["id"] for e in ejemplos]
    if len(ids) != len(set(ids)):
        raise ErrorDocumentacion("IDs de ejemplos duplicados")
    grupos = defaultdict(list)
    estados = defaultdict(set)
    transversales = []
    with TestClient(app, raise_server_exceptions=False) as cliente:
        for ej in ejemplos:
            clave = (ej["metodo"], ruta_de(ej["ruta"], spec))
            if not ej.get("transversal") and clave not in ops:
                raise ErrorDocumentacion(f"{ej['id']}: operación no declarada")
            result = ejecutar(cliente, ej)
            estado = result[0]
            if ej.get("transversal"):
                if clave in ops or estado not in (404, 405):
                    raise ErrorDocumentacion(f"{ej['id']}: error transversal inesperado")
                transversales.append((ej, result))
            else:
                if str(estado) not in ops[clave]["responses"]:
                    raise ErrorDocumentacion(f"{ej['id']}: estado HTTP {estado} no declarado")
                estados[clave].add(str(estado))
                grupos[clave].append((ej, result))
    for clave, op in ops.items():
        faltantes = set(op["responses"]) - estados[clave]
        if faltantes:
            raise ErrorDocumentacion(f"{clave[0]} {clave[1]} sin ejemplos HTTP: " + ", ".join(sorted(faltantes)))
    info = spec["info"]
    lineas = ["# Referencia de la API — " + info["title"], "",
              "Generado por generar_api_md.py a partir de OpenAPI y peticiones ASGI ejecutadas con TestClient. No editar a mano.", "",
              f"Versión del contrato: {info['version']}. Base: {BASE}.", "",
              info.get("description", ""), "",
              "Alcance: API principal, no proxy de interfaz. Datos exclusivamente ficticios; sin servidor externo ni Gemini real. Swagger en /docs; contrato en /openapi.json.", "",
              "Los comandos curl son para Bash (en Windows, Git Bash o Swagger con el mismo JSON). Los casos de configuración inválida o real sin clave requieren un laboratorio separado con la condición indicada; no modificar un servicio en ejecución.", "",
              "Única normalización de respuestas: los UUID de trace_id y X-Trace-ID se sustituyen por <variable> conservando el prefijo, después de comprobar su igualdad y formato. El resto del cuerpo, HTTP y cabeceras seleccionadas se obtiene de la ejecución.", "",
              "HTTP 200 es éxito de transporte: consultar estado y modo para distinguir respuesta, abstención y agenda ficticia. /salud no acredita conectividad con Gemini.", ""]
    for (metodo, ruta), op in ops.items():
        lineas += [f"## {metodo} {ruta}", "", op.get("summary", ""), "", op.get("description", ""), ""]
        for parametro in op.get("parameters", []):
            lineas += [f"- {parametro['in']}: {parametro['name']}, {regla(parametro.get('schema', {}))}. {parametro.get('description', '')}"]
        if "requestBody" in op:
            req = op["requestBody"]
            esquema = req["content"]["application/json"]["schema"]
            lineas += ["", f"**Cuerpo JSON** (obligatorio: {'sí' if req.get('required') else 'no'})", ""]
            lineas += tabla_campos(esquema_de(spec, esquema["$ref"]) if "$ref" in esquema else esquema)
        else:
            lineas += ["Sin cuerpo de petición.", ""]
        lineas += ["**Respuestas declaradas en OpenAPI**", "", "| HTTP | Significado | Esquema |", "|---|---|---|"]
        for codigo, respuesta in op["responses"].items():
            schema = respuesta.get("content", {}).get("application/json", {}).get("schema")
            lineas.append(f"| {codigo} | {respuesta['description']} | {tipo(schema) if schema else 'No detallado en OpenAPI'} |")
        lineas += ["", "**Ejemplos ejecutados**", ""]
        for ej, resultado in grupos[(metodo, ruta)]:
            lineas += seccion_ejemplo(ej, resultado)
    lineas += ["## Errores transversales", "", "HTTP 404 para rutas no registradas y 405 para métodos no permitidos; no son operaciones nuevas en OpenAPI. En 405 se conserva Allow.", ""]
    for ej, resultado in transversales:
        lineas += seccion_ejemplo(ej, resultado)
    lineas += ["## Esquemas del contrato", ""]
    for nombre, e in sorted(spec.get("components", {}).get("schemas", {}).items()):
        lineas += [f"### {nombre}", ""] + tabla_campos(e)
    lineas += ["## Interpretación de errores", "",
              "El esquema ErrorRespuesta define codigo, mensaje y campos cuando corresponde. El 503 de GET /salud es una excepción al formato común: su cuerpo real se muestra en E-02; OpenAPI no declara ese esquema detallado. No inferir éxito de generación por HTTP 200. Los estados funcionales declarados no necesariamente tienen un ejemplo alcanzable en el laboratorio.", ""]
    return "\n".join(lineas).rstrip() + "\n"


def documento():
    """Generar en hijo aislado; el padre no importa la aplicación ni altera su entorno."""
    with tempfile.TemporaryDirectory(prefix="b45_api_") as tmp:
        base = Path(tmp)
        env = entorno_limpio(base)
        guardia = base / "guardia"
        guardia.mkdir()
        (guardia / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        bloqueo = base / "red_bloqueada.txt"
        salida = base / "api.md"
        env.update(PYTHONPATH=str(guardia), B40_RED_BLOQUEADA=str(bloqueo))
        proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--worker", str(salida)],
                              cwd=RAIZ, env=env, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=180)
        intentos = len(bloqueo.read_text(encoding="utf-8").splitlines()) if bloqueo.exists() else 0
        if intentos:
            raise ErrorDocumentacion(f"intentos externos Python observados: {intentos}")
        if proc.returncode or not salida.is_file():
            # Solo mensajes controlados del worker, no stdout/logs crudos.
            mensajes = [l for l in proc.stdout.splitlines() if l.startswith("DOC_ERROR: ")]
            raise ErrorDocumentacion(mensajes[-1][11:] if mensajes else f"worker exit {proc.returncode}")
        return salida.read_text(encoding="utf-8")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--comprobar", action="store_true")
    a = p.parse_args(argv)
    try:
        resultado = documento()
        if a.comprobar:
            if not SALIDA.is_file() or SALIDA.read_text(encoding="utf-8") != resultado:
                print("docs/api.md esta desactualizado: ejecuta python generar_api_md.py")
                return 1
            print("docs/api.md esta al dia con el servicio; intentos externos Python: 0")
        else:
            SALIDA.write_text(resultado, encoding="utf-8", newline="\n")
            print(f"escrito docs/api.md: {len(EJEMPLOS)} ejemplos ejecutados; intentos externos Python: 0")
        return 0
    except (ErrorDocumentacion, OSError, subprocess.SubprocessError) as e:
        print(str(e) if isinstance(e, ErrorDocumentacion) else type(e).__name__)
        return 1


def worker(destino):
    try:
        import sitecustomize
        if not getattr(sitecustomize, "ACTIVA", False):
            raise ErrorDocumentacion("guardia Python no activa")
        if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
            raise ErrorDocumentacion("credenciales inesperadas")
        from servicio.main import app
        Path(destino).write_text(renderizar(app), encoding="utf-8", newline="\n")
        return 0
    except ErrorDocumentacion as e:
        print("DOC_ERROR: " + str(e))
        return 1
    except Exception as e:
        print("DOC_ERROR: " + type(e).__name__)
        return 1


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--worker":
        sys.exit(worker(sys.argv[2]))
    sys.exit(main())
