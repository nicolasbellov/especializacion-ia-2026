"""B44/L3: ocho reglas del README, adaptadas a Booking Core AI.

No ejecuta Docker ni comandos arbitrarios extraídos del README.
README-8 delega en la suite global offline acreditada (copia Git y guardia).
Ejecutar desde la raíz. --readme permite el control negativo sin editarla.
"""
import argparse
import ast
import re
import subprocess
import sys
from pathlib import Path

import buscar_secretos
from contar_friccion import normal

README = Path("README.md")
SECCIONES = {
    "requisitos": "Requisitos", "instalacion": "Instalación",
    "configuracion": "Configuración", "arrancar": "Cómo arrancar",
    "comprobar": "Cómo comprobar", "pruebas": "Pruebas",
    "decisiones": "Decisiones", "limitaciones": "Limitaciones",
    "estructura": "Estructura", "problemas": "Problemas frecuentes",
}
MODULOS = {"pytest", "venv", "uvicorn", "pip", "unittest"}
PRUEBA = "python verificar_suite_global.py"
PERMITIDAS = {".env", ".venv", ".local/venv-capstone"}
EXTENSIONES = (".py", ".md", ".yaml", ".yml", ".txt", ".png", ".json", ".jsonl", ".drawio", ".env")
CERCA = re.compile(r"(?ms)^(\x60{3,}|~{3,})[^\n]*\n(.*?)^\1[ \t]*$")


def secciones(texto):
    """No reconoce como títulos los ejemplos dentro de bloques de código."""
    limpio = CERCA.sub(lambda m: "\n" * m.group().count("\n"), texto)
    titulos = list(re.finditer(r"(?m)^#{1,3} +(.+)$", limpio))
    return {normal(m.group(1)): limpio[m.end():titulos[i+1].start()]
            if i+1 < len(titulos) else limpio[m.end():]
            for i, m in enumerate(titulos)}


def cuerpo_de(texto, clave):
    # Mantener los bloques completos: secciones() solo se usa para títulos.
    mascara = CERCA.sub(lambda m: re.sub(r"[^\n]", " ", m.group()), texto)
    titulos = list(re.finditer(r"(?m)^#{1,3} +(.+)$", mascara))
    for i, m in enumerate(titulos):
        if clave in normal(m.group(1)):
            return texto[m.end():titulos[i+1].start() if i+1 < len(titulos) else len(texto)]
    return ""


def bloques(texto):
    return [[l.strip() for l in m.group(2).splitlines()
             if l.strip() and not l.strip().startswith("#")]
            for m in CERCA.finditer(texto)]


def candidatos(texto):
    return ([l for b in bloques(texto) for l in b]
            + re.findall(r"\x60([^\x60\n]+)\x60", CERCA.sub("", texto)))


def resultado(problemas, evidencia):
    return (False, "; ".join(sorted(set(problemas)))) if problemas else (True, evidencia)


def secciones_presentes(texto):
    titulos = list(secciones(texto))
    faltan = [nombre for clave, nombre in SECCIONES.items()
              if not any(clave in t for t in titulos)]
    return resultado(["faltan las secciones: " + ", ".join(faltan)] if faltan else [],
                     f"{len(SECCIONES)} secciones presentes")


def inventario_variables():
    declaradas = set(re.findall(r"(?m)^([A-Z][A-Z0-9_]*)=", Path(".env.example").read_text(encoding="utf-8")))
    leidas = set()
    for carpeta in ("servicio", "interfaz"):
        for ruta in Path(carpeta).glob("*.py"):
            arbol = ast.parse(ruta.read_text(encoding="utf-8"))
            for nodo in ast.walk(arbol):
                if not isinstance(nodo, ast.Call) or not nodo.args:
                    continue
                funcion = ast.unparse(nodo.func)
                arg = nodo.args[0]
                if funcion in {"os.environ.get", "os.getenv", "environ.get", "getenv"} and isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    leidas.add(arg.value)
    compose = Path("compose.yaml").read_text(encoding="utf-8")
    interpoladas = set(re.findall(r"\$\{([A-Z][A-Z0-9_]*)", compose))
    # Variables inyectadas directamente por Compose (p. ej. API_URL).
    cableadas = set(re.findall(r"(?m)^\s+([A-Z][A-Z0-9_]*):\s", compose))
    return declaradas, leidas, interpoladas, cableadas


def variables(texto):
    declaradas, leidas, interpoladas, cableadas = inventario_variables()
    esperadas = declaradas | leidas | interpoladas
    lineas = {}
    for linea in cuerpo_de(texto, "configuracion").splitlines():
        for n in re.findall(r"\x60([A-Z][A-Z0-9_]{2,})\x60", linea):
            lineas.setdefault(n, linea)
    problemas = [f"{n} se lee en el codigo y no esta en .env.example ni cableado por Compose"
                 for n in leidas - declaradas - cableadas]
    problemas += [f"{n} no esta documentada en el README" for n in esperadas - lineas.keys()]
    problemas += [f"{n} esta en el README y no existe en el inventario" for n in lineas.keys() - esperadas]
    for n, linea in lineas.items():
        etiqueta = "(secreto)" if buscar_secretos.NOMBRE_SECRETO.fullmatch(n) else "(configuracion)"
        if etiqueta not in normal(linea):
            problemas.append(f"{n} no declara tipo {etiqueta}")
    return resultado(problemas, f"{len(esperadas)} variables de plantilla, API, interfaz y Compose documentadas")


def ruta_local(nombre):
    return nombre.replace("\\", "/").strip("\"'")


def comandos_validos(texto):
    problemas, vistos = [], 0
    for c in candidatos(texto):
        c = re.sub(r"^&\s+\$py\s+", "python ", c)
        m = re.match(r"^(?:python(?:3(?:\.\d+)?)?|py(?:\s+-3\.12)?)\s+(-m\s+([\w.]+)|([^\s]+\.py))", c)
        if m:
            vistos += 1
            if m.group(2) and m.group(2) not in MODULOS:
                problemas.append(f"modulo desconocido: {m.group(2)}")
            if m.group(3) and not Path(ruta_local(m.group(3))).is_file():
                problemas.append(f"no existe {m.group(3)}")
        m = re.search(r"(?:^|\s)pip\s+install\s+-r\s+([^\s]+)", c)
        if m:
            vistos += 1
            if not Path(ruta_local(m.group(1))).is_file():
                problemas.append(f"no existe {m.group(1)}")
        m = re.match(r"^(?:cp|Copy-Item)\s+(\S+)\s+\S+", c)
        if m:
            vistos += 1
            if not Path(ruta_local(m.group(1))).is_file():
                problemas.append(f"no existe {m.group(1)}")
        if c.startswith("docker compose "):
            # Se comprueban sus referencias; la ejecución corresponde al stack.
            for archivo in re.findall(r"(?:--env-file|-f)\s+(\S+)", c):
                vistos += 1
                if not Path(ruta_local(archivo)).is_file():
                    problemas.append(f"no existe {archivo}")
    if not vistos:
        problemas.append("el README no trae ningun comando verificable")
    return resultado(problemas, f"{vistos} referencias de comandos verificadas")


def rutas_validas(texto):
    problemas, vistas = [], set()
    sin_bloques = CERCA.sub("", texto)
    tokens = re.findall(r"\x60([^\x60\s]+)\x60", sin_bloques)
    links = re.findall(r"(?<!!)\[[^\]\n]+\]\(([^)\s]+)\)|!\[[^\]\n]*\]\(([^)\s]+)\)", sin_bloques)
    tokens += [a or b for a, b in links]
    for token in tokens:
        c = ruta_local(token).split("#", 1)[0]
        if not c or c.startswith(("/", "http:", "https:", "mailto:")) or c in PERMITIDAS:
            continue
        if re.search(r"[{}*<>=]", c) or c.startswith((".venv/", ".local/venv-capstone/")):
            continue
        if "/" in c or c.endswith(EXTENSIONES) or c in {"Dockerfile", ".env.example", ".gitignore"}:
            vistas.add(c)
            if not Path(c.rstrip("/")).exists():
                problemas.append(f"no existe {c}")
    if not vistas:
        problemas.append("el README no cita ningun archivo del proyecto")
    return resultado(problemas, f"{len(vistas)} rutas citadas, todas existen")


def puertos(texto):
    compose = Path("compose.yaml").read_text(encoding="utf-8")
    reales = set(re.findall(r'(?m)^\s*-\s*["\x27]?(?:127\.0\.0\.1:)?(\d+):\d+["\x27]?\s*$', compose))
    citados = set(re.findall(r"(?:127\.0\.0\.1|localhost):(\d+)", texto))
    problemas = [f"el puerto {p} de compose.yaml no esta" for p in reales - citados]
    problemas += [f"el README usa {p} y compose.yaml no" for p in citados - reales]
    if not reales:
        problemas.append("no se reconocen puertos publicados en Compose")
    return resultado(problemas, "puertos del README: " + ", ".join(sorted(reales)))


def sin_secretos(texto):
    problemas = []
    for n, linea in enumerate(texto.splitlines(), 1):
        if buscar_secretos.CLAVE_GOOGLE.search(linea):
            problemas.append(f"linea {n}: clave")
        if any(buscar_secretos.valor_literal(m) is not None for m in buscar_secretos.ASIGNACION.finditer(linea)):
            problemas.append(f"linea {n}: valor de secreto")
    return resultado(problemas, "ninguna coincidencia de clave ni valor de secreto (heuristico)")


def version_de_python(texto):
    imagenes = set()
    for ruta in (Path("Dockerfile"), Path("interfaz/Dockerfile")):
        m = re.search(r"(?m)^FROM python:(\d+\.\d+)", ruta.read_text(encoding="utf-8"))
        if not m:
            return False, f"no se reconoce version en {ruta}"
        imagenes.add(m.group(1))
    # Solo en requisitos actuales; no dejar que una mención histórica o de host oculte un desfase.
    cuerpo = cuerpo_de(texto, "requisitos")
    citadas = set(re.findall(r"Python (\d+\.\d+)(?:\s*\(imagen(?:es)?\))", cuerpo))
    return resultado(["las imagenes usan " + ", ".join(sorted(imagenes)) +
                      "; versiones de imagen declaradas: " + (", ".join(sorted(citadas)) or "ninguna")]
                     if imagenes != citadas else [],
                     "Python de imagenes: " + ", ".join(sorted(imagenes)))


def comando_pruebas(texto):
    return PRUEBA if PRUEBA in candidatos(cuerpo_de(texto, "pruebas")) else None


def pruebas_ejecutan(texto):
    if comando_pruebas(texto) is None:
        return False, "falta comando de suite global offline en Pruebas"
    r = subprocess.run([sys.executable, "verificar_suite_global.py"], timeout=1500)
    return (r.returncode == 0, f"suite global offline exit {r.returncode}")


REGLAS = (
    ("secciones", secciones_presentes), ("variables", variables),
    ("comandos", comandos_validos), ("rutas", rutas_validas),
    ("puertos", puertos), ("secretos", sin_secretos),
    ("version de Python", version_de_python), ("pruebas", pruebas_ejecutan),
)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--readme", type=Path, default=README)
    a = p.parse_args(argv)
    texto = a.readme.read_text(encoding="utf-8")
    cumplidas = 0
    for i, (nombre, regla) in enumerate(REGLAS, 1):
        try:
            ok, evidencia = regla(texto)
        except (OSError, ValueError, SyntaxError, subprocess.SubprocessError) as e:
            ok, evidencia = False, f"error de comprobacion: {type(e).__name__}"
        cumplidas += int(ok)
        print(f"{'PASA ' if ok else 'FALLA'} README-{i} {nombre} -> {evidencia}", flush=True)
    print(f"\n{cumplidas} de {len(REGLAS)} comprobaciones cumplidas")
    return 0 if cumplidas == len(REGLAS) else 1


if __name__ == "__main__":
    sys.exit(main())
