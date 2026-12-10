"""Dos registros reales y contrapruebas B41/L1; fuentes de trabajo intactas."""
import hashlib
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import registrar_ejecucion as re
import verificar_ejecucion as ve

RAIZ = re.RAIZ
MANUAL = """## Qué se observó

En B40 se comprobó que un HTTP 200 y contenedores saludables no garantizan corrección funcional: el mutante de agenda publicó una franja ocupada y EJE-4 lo detectó. La recuperación offline depende de reglas léxicas y el acceso a la agenda exige una consulta ficticia explícita. Se preservaron los archivos originales después de los experimentos.

## Qué no se probó

Esta ejecución no acredita Gemini real, búsqueda semántica vectorial por HTTP, concurrencia, auditoría integral de privacidad y trazas, instalación limpia cronometrada ni conexión a sistemas productivos. La auditoría Python no equivale a una desconexión física.

## Siguiente paso

Revisar y declarar los componentes de respaldo según B41/L2, diferenciándolos de los simuladores de esta ejecución.
"""


def cmd(args, cwd=RAIZ):
    subprocess.run(args, cwd=cwd, check=True, timeout=1600)


def exigir(ok, mensaje):
    if not ok:
        raise RuntimeError(mensaje)


def esperar_salud():
    for _ in range(45):
        if ve.solucion_responde()[0]:
            return
        time.sleep(2)
    raise RuntimeError("No se recuperó interfaz académica")


def ejecutar():
    exigir(Path.cwd() == RAIZ, "Ejecutar desde raíz")
    exigir(not re.REGISTRO.exists(), "Ya existe registro; preservar y revisar antes de repetir laboratorio")
    estado = re.estado_git()
    exigir(estado[1] == 0, "Cambios versionados preexistentes")
    # Primera generación: una copia Git independiente con comentario local.
    # La API sigue ejecutando el commit confirmado; el registro lo distingue.
    with tempfile.TemporaryDirectory(prefix="b41_registro_") as tmp:
        copia = Path(tmp) / "repo"
        cmd(["git", "worktree", "add", "--detach", str(copia), estado[0]])
        ruta = copia / "servicio/logica.py"
        original = ruta.read_bytes()
        registro = copia / "docs/registro_ejecucion.md"
        try:
            ruta.write_bytes(original + b"\n# B41: comentario local sin confirmar\n")
            print("\n=== GENERACION 1: COPIA CON CAMBIO LOCAL ===", flush=True)
            cmd([sys.executable, "registrar_ejecucion.py"], copia)
            primero = registro.read_bytes().decode("utf-8")
            exigir("con cambios sin confirmar" in re.separar(primero)[1], "No detectó cambio local")
            print("Cambio local declarado; pruebas e imagen corresponden al commit.", flush=True)
            # Completar zona manual con interpretación propuesta basada en B40.
            antes, zona, _ = re.separar(primero)
            semilla = antes + re.INICIO + zona + re.FIN + "\n\n" + MANUAL
            re.guardar(re.REGISTRO, semilla)
        finally:
            ruta.write_bytes(original)
            if registro.exists():
                registro.unlink()
            cmd(["git", "worktree", "remove", str(copia)])
    print("\n=== GENERACION 2: CODIGO CONFIRMADO ===", flush=True)
    cmd([sys.executable, "registrar_ejecucion.py"])
    segundo = re.REGISTRO.read_bytes().decode("utf-8")
    exigir(re.separar(semilla)[::2] == re.separar(segundo)[::2], "Notas manuales cambiaron")
    fecha = lambda t: next(l for l in re.separar(t)[1].splitlines() if "Fecha (UTC)" in l)
    exigir(fecha(primero) != fecha(segundo), "Fecha no se actualizó")
    exigir("sin cambios versionados" in re.separar(segundo)[1], "Código final no confirmado")
    exigir("[COMPLETAR]" not in segundo and not re.con_forma_de_secreto(segundo),
           "Registro incompleto o sospechoso")
    print("Fecha actualizada y zonas manuales intactas.", flush=True)
    digest = hashlib.sha256(re.REGISTRO.read_bytes()).hexdigest()
    try:
        print("\n=== CONTRAPRUEBA: INTERFAZ DETENIDA ===", flush=True)
        cmd(re.DC + ["stop", "interfaz"])
        exigir(re.main() == 1, "Registró sin interfaz")
        exigir(hashlib.sha256(re.REGISTRO.read_bytes()).hexdigest() == digest, "Registro modificado sin salud")
    finally:
        cmd(re.DC + ["start", "interfaz"])
        esperar_salud()
    print("\n=== CONTRAPRUEBA: SECRETO FICTICIO ===", flush=True)
    anterior = list(re.COMPONENTES)
    try:
        re.COMPONENTES.append(("Control", "simulado", "DEMO_" + "KEY" + "=" + "valor-ficticio-no-valido"))
        exigir(re.main() == 1, "Aceptó texto con forma de secreto")
        exigir(hashlib.sha256(re.REGISTRO.read_bytes()).hexdigest() == digest, "Registro modificado por secreto")
    finally:
        re.COMPONENTES[:] = anterior
    exigir(re.estado_git() == estado, "Estado Git original cambió")
    exigir(ve.solucion_responde()[0], "Composición original no saludable")
    print("CONTROLES B41/L1: cambio local, regeneración, caída y secreto detectados; original intacto.", flush=True)
    print("\n=== REGISTRO FINAL ===\n" + segundo, flush=True)


if __name__ == "__main__":
    try:
        ejecutar()
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
        print("B41/L1 NO ACREDITADA:", error, flush=True)
        sys.exit(1)
