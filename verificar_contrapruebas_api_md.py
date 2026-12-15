"""B45/L1: tres contrapruebas oficiales en copias Git desechables.

Usa el documento generado por el estudiante, nunca respuestas fabricadas.
No ejecuta Docker, no cambia el runtime original ni repite pytest global.
"""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from probar_en_frio import entorno_limpio

RAIZ = Path(__file__).resolve().parent
# Trazabilidad de la base. El generador y los ejemplos siguen fijados a la
# certificación original; solo avanza la instantánea del servicio documentado.
# - BASE_ORIGINAL: B45/L1 (11/12/2026), contrapruebas 3/3 con docs/api.md de 13480 bytes.
# - BASE: DOC-2 (15/12/2026) describe Salud.entorno; docs/api.md regenerado, 13614 bytes.
# Si cambia el contrato del servicio, mover BASE al commit que lo introduce.
BASE_ORIGINAL = "cdd12f0ad8573cd3cf6f587beae1211a9aa73eba"
BASE = "b473f968381abe42a3a4de104dd1f696e0caa31d"
IMPLEMENTACION = ("generar_api_md.py", "ejemplos_api.py")
DOC = Path("docs/api.md")
DESFASE = "docs/api.md esta desactualizado"
ACTUAL = "docs/api.md esta al dia con el servicio"


def exigir(ok, mensaje):
    if not ok:
        raise AssertionError(mensaje)


def git(*args):
    return subprocess.check_output(["git", "-C", str(RAIZ), *args], timeout=120)


def ejecutar(copia, env, argumentos, codigo, marca):
    p = subprocess.run([sys.executable, "generar_api_md.py", *argumentos],
                       cwd=copia, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=240)
    salida = p.stdout.strip()
    exigir(p.returncode == codigo and marca in salida,
           f"Resultado inesperado: exit {p.returncode}; {salida}")
    print(f"Exit {p.returncode}: {salida}", flush=True)


def reemplazar(ruta, anterior, nuevo):
    t = ruta.read_text(encoding="utf-8")
    exigir(t.count(anterior) == 1, "Selector de mutacion no unico")
    ruta.write_text(t.replace(anterior, nuevo, 1), encoding="utf-8", newline="\n")


def main():
    exigir(Path.cwd() == RAIZ, "Ejecutar desde raiz")
    exigir(not git("status", "--porcelain", "--untracked-files=no"), "Cambios versionados locales")
    head, estado = git("rev-parse", "HEAD"), git("status", "--porcelain")
    original = (RAIZ / DOC).read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    print(f"Documento original: {len(original)} bytes; SHA256 {digest}", flush=True)
    with tempfile.TemporaryDirectory(prefix="b45_mutantes_") as tmp:
        base = Path(tmp)
        env = entorno_limpio(base)
        archivo = base / "fuentes.zip"
        origen = base / "origen"
        origen.mkdir()
        git("archive", "--format=zip", "-o", str(archivo), BASE)
        with zipfile.ZipFile(archivo) as z:
            z.extractall(origen)
        exigir(not any((origen / n).exists() for n in (".env", "vectorstore", ".venv")),
               "La copia contiene datos locales")
        historica = base / "historica"
        historica.mkdir()
        git("archive", "--format=zip", "-o", str(archivo), BASE_ORIGINAL, "--", *IMPLEMENTACION)
        with zipfile.ZipFile(archivo) as z:
            z.extractall(historica)
        for n in IMPLEMENTACION:
            exigir((origen / n).read_bytes() == (RAIZ / n).read_bytes(),
                   f"Implementacion diferente de la base: {n}")
            exigir((historica / n).read_bytes() == (RAIZ / n).read_bytes(),
                   f"Implementacion diferente de la certificacion original: {n}")
        print(f"Base de servicio {BASE}; implementacion identica a la original {BASE_ORIGINAL}", flush=True)
        (origen / DOC).write_bytes(original)
        ejecutar(origen, env, ["--comprobar"], 0, ACTUAL)

        print("\nM1: cambio del mensaje real de HTTP 404", flush=True)
        m1 = base / "m1"
        shutil.copytree(origen, m1)
        reemplazar(m1 / "servicio/errores.py", "El recurso solicitado no existe.",
                    "El recurso solicitado no fue localizado.")
        ejecutar(m1, env, ["--comprobar"], 1, DESFASE)
        exigir((m1 / DOC).read_bytes() == original, "Comprobar modifico documento")
        ejecutar(m1, env, [], 0, "12 ejemplos ejecutados")
        exigir((m1 / DOC).read_bytes() != original, "Regeneracion no reflejo el cambio")
        ejecutar(m1, env, ["--comprobar"], 0, ACTUAL)
        print("PASS M1: desfase detectado y regenerado en copia", flush=True)

        print("\nM2: endpoint GET /version sin ejemplo", flush=True)
        m2 = base / "m2"
        shutil.copytree(origen, m2)
        ruta = m2 / "servicio/main.py"
        ruta.write_text(ruta.read_text(encoding="utf-8") +
                        '\n\n@app.get("/version")\ndef version_b45():\n    return {"version": "mutante"}\n',
                        encoding="utf-8", newline="\n")
        ejecutar(m2, env, [], 1, "sin ejemplos: GET /version")
        exigir((m2 / DOC).read_bytes() == original, "Generador sobrescribio documento al fallar")
        print("PASS M2: generacion rechazada, documento conservado", flush=True)

        print("\nM3: edicion manual del documento", flush=True)
        m3 = base / "m3"
        shutil.copytree(origen, m3)
        (m3 / DOC).write_bytes(original + b"\nNota manual de prueba.\n")
        alterado = (m3 / DOC).read_bytes()
        ejecutar(m3, env, ["--comprobar"], 1, DESFASE)
        exigir((m3 / DOC).read_bytes() == alterado, "Comprobar modifico documento")
        ejecutar(m3, env, [], 0, "12 ejemplos ejecutados")
        exigir((m3 / DOC).read_bytes() == original, "Documento no restaurado byte a byte")
        ejecutar(m3, env, ["--comprobar"], 0, ACTUAL)
        print("PASS M3: desfase detectado y documento restaurado byte a byte", flush=True)

    exigir((RAIZ / DOC).read_bytes() == original, "Documento original alterado")
    exigir(git("rev-parse", "HEAD") == head and git("status", "--porcelain") == estado,
           "Git original alterado")
    print("\nCONTRAPRUEBAS API: 3/3; copias eliminadas; documento y Git originales intactos", flush=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, OSError, subprocess.SubprocessError) as e:
        print("CONTRAPRUEBAS NO ACREDITADAS:", e, flush=True)
        sys.exit(1)
