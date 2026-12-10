"""B41/L3: contrapruebas sobre el registro generado, sin alterar el original."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile

import verificar_registro as vr

RAIZ = vr.RAIZ


def exigir(ok, mensaje):
    if not ok:
        raise RuntimeError(mensaje)


def cmd(*args, cwd=RAIZ):
    subprocess.run(["git", *args], cwd=cwd, check=True, timeout=90)


def prueba(titulo, texto, regla, raiz=RAIZ):
    print("\n=== " + titulo + " ===", flush=True)
    resultado = vr.comprobar(texto, raiz)
    exigir({k for k, v in resultado.items() if not v} == {regla},
           "No se detectó exclusivamente " + regla)


def ejecutar():
    original = vr.REGISTRO.read_bytes()
    texto = original.decode("utf-8").replace("\r\n", "\n")
    exigir(all(vr.comprobar(texto).values()), "Registro base no aprobado")
    _, manual = vr.zonas(texto)
    siguiente = vr.seccion(manual, "Siguiente paso")
    exigir(siguiente and texto.count(siguiente) == 1, "Siguiente paso ambiguo")
    prueba("MANUAL INCOMPLETO", texto.replace(siguiente, "[COMPLETAR]", 1), "REG-2")
    fila = next(l for l in texto.splitlines() if l.startswith("| E-01 |"))
    exigir(fila.endswith("| pasa |"), "Fila base inesperada")
    prueba("TABLA INCOHERENTE", texto.replace(fila, fila.removesuffix("| pasa |") + "| falla |", 1), "REG-4")
    prueba("ESTADO SUCIO DECLARADO (copia documental)", texto.replace(
        "sin cambios versionados; 0 cambios versionados", "con cambios sin confirmar; 1 cambios versionados", 1), "REG-3")
    prueba("SECRETO FICTICIO", texto + "\nDEMO_" + "KEY" + "=" + "valor-ficticio-no-valido", "REG-6")
    limites = vr.seccion(manual, "Qué no se probó")
    exigir(limites and "respaldo" in limites.lower(), "Se esperaba respaldo declarado")
    prueba("RESPALDO NO DECLARADO", texto.replace(limites, "No se ejecutó Gemini ni se validó la pertinencia semántica de la recuperación.", 1), "REG-5")
    with tempfile.TemporaryDirectory(prefix="b41_reg_") as temp:
        copia = Path(temp) / "repo"
        cmd("worktree", "add", "--detach", str(copia), "HEAD")
        try:
            # No editar el registro ni fuentes del repositorio de trabajo.
            ruta = copia / "servicio/logica.py"
            ruta.write_bytes(ruta.read_bytes() + b"\n# B41: cambio experimental confirmado\n")
            cmd("add", "--", "servicio/logica.py", cwd=copia)
            cmd("-c", "user.name=Laboratorio B41", "-c", "user.email=lab@example.invalid",
                "-c", "commit.gpgsign=false", "commit", "-m", "test: cambio temporal B41",
                "--", "servicio/logica.py", cwd=copia)
            prueba("CODIGO CONFIRMADO POSTERIOR (worktree aislado)", texto, "REG-3", copia)
        finally:
            # Solo el worktree temporal de este laboratorio.
            cmd("worktree", "remove", str(copia))
    exigir(hashlib.sha256(vr.REGISTRO.read_bytes()).digest() == hashlib.sha256(original).digest(),
           "Registro original cambió")
    exigir(all(vr.comprobar(texto).values()), "Registro original no aprobado")
    print("CONTRAPRUEBAS REG: 6/6 detectadas; original intacto, 6/6.", flush=True)


if __name__ == "__main__":
    try:
        ejecutar()
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
        print("CONTRAPRUEBAS REG NO ACREDITADAS:", type(error).__name__, flush=True)
        sys.exit(1)
