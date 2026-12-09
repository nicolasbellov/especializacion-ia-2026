"""Introduce D1-D5 en copias temporales; nunca edita archivos del repositorio."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

LAB = Path(__file__).resolve().parent
REL = Path("practicas/u3_4/b39_l1")
DEFECTOS = [
    ("D1", "if any(palabra in consulta for palabra in e[\"palabras\"])", "if False", "recuperar", (2, 3, 1)),
    ("D2", "contexto = \"\\n\".join(f\"- {f['texto']}\" for f in fragmentos)", 'contexto = ""', "prompt", (2, 3, 0)),
    ("D3", "return lineas[0] if lineas else SIN_INFORMACION", 'return {"respuesta": lineas[0]} if lineas else SIN_INFORMACION', "modelo", (2, 1, 1)),
    ("D4", 'if fragmento["fuente"] not in fuentes:', "if True:", "empaquetar", (1, 0, 0)),
    ("D5", '"texto": e["texto"]', '"contenido": e["texto"]', "recuperar", (3, 3, 1)),
]


def ejecutar_suite(texto, etiqueta):
    with tempfile.TemporaryDirectory(prefix="b39_") as temporal:
        raiz = Path(temporal)
        copia = raiz / REL
        shutil.copytree(LAB, copia, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        (copia / "cadena_b39.py").write_text(texto, encoding="utf-8")
        reporte = raiz / "resultado.xml"
        p = subprocess.run(
            [sys.executable, "-m", "pytest", str(REL / "tests"), "-q",
             "--tb=short", "--junitxml", str(reporte)],
            cwd=raiz, capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=120,
        )
        if not reporte.exists() or p.returncode not in (0, 1):
            raise RuntimeError(f"{etiqueta}: pytest exit={p.returncode}\n{p.stdout}\n{p.stderr}")
        casos = list(ET.parse(reporte).iter("testcase"))
        if len(casos) != 22 or any(c.find("error") is not None or c.find("skipped") is not None for c in casos):
            raise RuntimeError(f"{etiqueta}: suite incompleta o con errores de infraestructura")
        fallos = [c.attrib["classname"] for c in casos if c.find("failure") is not None]
        if bool(fallos) != (p.returncode == 1):
            raise RuntimeError(f"{etiqueta}: salida inconsistente")
        print(f"{etiqueta}: {len(casos) - len(fallos)}/{len(casos)} PASS; {len(fallos)} FAIL; pytest exit={p.returncode}", flush=True)
        return fallos


def main():
    original = (LAB / "cadena_b39.py").read_text(encoding="utf-8")
    if ejecutar_suite(original, "BASE"):
        return 1
    exitos = 0
    for id_, antes, despues, componente, esperado in DEFECTOS:
        if original.count(antes) != 1:
            raise RuntimeError(f"{id_}: no se encontró exactamente un punto de mutación")
        fallos = ejecutar_suite(original.replace(antes, despues, 1), id_)
        parciales = [f for f in fallos if "test_b39_cadena" not in f and "test_b39_http" not in f]
        cadena = sum("test_b39_cadena" in f for f in fallos)
        http = sum("test_b39_http" in f for f in fallos)
        observado = (len(parciales), cadena, http)
        ok = bool(parciales) and all(f.endswith("test_b39_" + componente) for f in parciales) and observado == esperado
        print(f"  {componente}: parciales/cadena/HTTP = {observado}; esperado {esperado}; {'OK' if ok else 'FALLA'}", flush=True)
        exitos += int(ok)
        # Nueva copia de la versión original: demuestra reversión después de cada defecto.
        if ejecutar_suite(original, f"REVERSION {id_}"):
            return 1
    intacto = (LAB / "cadena_b39.py").read_text(encoding="utf-8") == original
    print(f"Defectos detectados y localizados: {exitos}/5; archivo original intacto: {intacto}")
    return 0 if exitos == 5 and intacto else 1


if __name__ == "__main__":
    sys.exit(main())
