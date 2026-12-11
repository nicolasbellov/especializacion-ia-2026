"""B44/L3: cinco contrapruebas estáticas en una copia Git desechable.

Usa las funciones reales del verificador, sin repetir README-8 (suite
global ya acreditada). No modifica el repositorio ni ejecuta Docker.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

import verificar_readme as v

RAIZ = Path(__file__).resolve().parent
CERTIFICADO = "99e365a6dfc24da6793b32a7b85c59e9a4e6c834"


def git(*args):
    return subprocess.check_output(["git", "-C", str(RAIZ), *args], timeout=120)


def comprobar(condicion, mensaje):
    if not condicion:
        raise AssertionError(mensaje)


def texto(ruta):
    return ruta.read_text(encoding="utf-8")


def escribir(ruta, contenido):
    ruta.write_text(contenido, encoding="utf-8", newline="\n")


def medir():
    doc = texto(Path("README.md"))
    return [(i, *regla(doc)) for i, (_, regla) in enumerate(v.REGLAS[:7], 1)]


def base_correcta():
    fallas = [i for i, ok, _ in medir() if not ok]
    comprobar(not fallas, f"Reglas estaticas inesperadamente fallidas: {fallas}")


def sustituir(ruta, anterior, nuevo):
    contenido = texto(ruta)
    comprobar(contenido.count(anterior) == 1, "Selector de mutacion no es unico")
    escribir(ruta, contenido.replace(anterior, nuevo, 1))


def mutacion(nombre, regla, marcas, ruta, modificar):
    original = ruta.read_bytes()
    try:
        modificar(ruta)
        doc = texto(Path("README.md"))
        ok, evidencia = v.REGLAS[regla - 1][1](doc)
        comprobar(not ok and all(m in evidencia for m in marcas),
                  f"{nombre}: no detectado por README-{regla}")
        # Las evidencias de secretos solo contienen números de línea y tipo.
        print(f"DETECTADO {nombre}: FALLA README-{regla} -> {evidencia}", flush=True)
    finally:
        ruta.write_bytes(original)
    base_correcta()
    print(f"RESTAURADO {nombre}: 7/7 reglas estaticas", flush=True)


def main():
    comprobar(Path.cwd() == RAIZ, "Ejecutar desde raiz")
    comprobar(not git("status", "--porcelain", "--untracked-files=no"), "Cambios versionados locales")
    head = git("rev-parse", "HEAD")
    estado = git("status", "--porcelain")
    with tempfile.TemporaryDirectory(prefix="b44_mutantes_") as tmp:
        base = Path(tmp)
        archivo = base / "fuentes.zip"
        copia = base / "repo"
        copia.mkdir()
        git("archive", "--format=zip", "-o", str(archivo), CERTIFICADO)
        with zipfile.ZipFile(archivo) as z:
            z.extractall(copia)
        comprobar((copia / "verificar_readme.py").read_bytes() ==
                  (RAIZ / "verificar_readme.py").read_bytes(),
                  "El verificador difiere de la version certificada")
        comprobar(not any((copia / n).exists() for n in (".env", "vectorstore", ".venv")),
                  "La copia contiene archivos locales")
        try:
            os.chdir(copia)
            base_correcta()
            print("BASE CERTIFICADA: 7/7 reglas estaticas", flush=True)
            mutacion("M1 variable REGION", 2, ["REGION"], Path("servicio/config.py"),
                     lambda p: escribir(p, texto(p) + '\n# Mutante B44\nos.getenv("REGION")\n'))
            ruta = Path("verificar_suite_global.py")
            temporal = ruta.with_suffix(".mutante")
            ruta.rename(temporal)
            try:
                ok, evidencia = v.comandos_validos(texto(Path("README.md")))
                comprobar(not ok and "verificar_suite_global.py" in evidencia,
                          "M2 comando roto no detectado")
                print("DETECTADO M2 comando roto: FALLA README-3 -> " + evidencia, flush=True)
            finally:
                temporal.rename(ruta)
            base_correcta()
            print("RESTAURADO M2 comando roto: 7/7 reglas estaticas", flush=True)
            mutacion("M3 puerto cambiado", 5, ["8080", "9090"], Path("compose.yaml"),
                     lambda p: sustituir(p, "127.0.0.1:8080:8000", "127.0.0.1:9090:8000"))
            mutacion("M4 secreto sintetico", 6, ["clave", "valor de secreto"], Path("README.md"),
                     lambda p: escribir(p, texto(p) + "\nGEMINI_API_" + "KEY=" + "AI" + "za" + "x" * 35 + "\n"))
            mutacion("M5 Python de imagen", 7, ["3.12"], Path("Dockerfile"),
                     lambda p: sustituir(p, "FROM python:3.11-slim", "FROM python:3.12-slim"))
        finally:
            os.chdir(RAIZ)
    comprobar(git("rev-parse", "HEAD") == head and git("status", "--porcelain") == estado,
              "El estado Git original cambio")
    print("CONTRAPRUEBAS README: 5/5 detectadas; copia eliminada; Git original intacto", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, OSError, subprocess.SubprocessError) as e:
        print("CONTRAPRUEBAS NO ACREDITADAS:", e, flush=True)
        sys.exit(1)
