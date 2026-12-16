"""B38/L1: cinco controles de secretos. Heuristico; no audita historial Git.

Uso:
    python buscar_secretos.py IMAGEN        # SEC-1 a SEC-5
    python buscar_secretos.py --sin-imagen  # SEC-1 a SEC-4; SEC-5 queda sin evaluar
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
NOMBRE = r"[A-Z_][A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Z0-9_]*|KEY|TOKEN|SECRET|PASSWORD"
NOMBRE_SECRETO = re.compile(r"^(?:" + NOMBRE + r")$")
PREFIJO = r"\b(?:" + NOMBRE + r")\s*=(?!=)\s*"
ASIGNACION_PY = re.compile(PREFIJO + r"""["']([^"'\r\n]+)["']""")
ASIGNACION = re.compile(PREFIJO + r"""(?:["']([^"'\r\n]+)["']|([^\s"'`<>{},;]+))""")
SIN_IMAGEN = "--sin-imagen"
# U3.7: excepciones estrictas para fixtures sinteticos ya revisados. Cada una
# es un archivo concreto y la huella SHA-256 de UNA linea exacta (sin espacios
# exteriores). No se excluye el archivo: cualquier otra linea, la misma linea
# modificada o la misma linea en otro archivo se siguen informando.
FIXTURES_SINTETICOS = {
    ("verificar_suite_global.py",
     "39cc51af1ef0f6530c6800d205d75553a406f2b4ecd7d25d211cbf02cf7702a6"):
        "clave ficticia del entorno de la suite protegida B40",
    ("verificar_contrapruebas_readme.py",
     "275b4ee365a32b7a4db7cb0d408eff6f8b3ab1bdfe3c80398d30c3f0a19cb2c8"):
        "mutacion M4: secreto sintetico construido por fragmentos",
}


def ocultar(valor):
    # No se imprime ni siquiera un prefijo de la credencial.
    return "***"


def git(*args):
    r = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def archivos():
    # Rastreado y nuevo no ignorado; evita virtualenv, .git y .local.
    codigo, salida = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    if codigo != 0:
        raise RuntimeError("No se pudo enumerar el repositorio")
    for nombre in sorted(set(salida.split("\0"))):
        if not nombre:
            continue
        ruta = Path(nombre)
        if ruta.name == ".env" or ruta.is_symlink() or not ruta.is_file():
            continue
        yield ruta


def valor_literal(m):
    valor = next((g for g in m.groups() if g is not None), "").strip()
    # Referencias a variables, expresiones y valores vacios no son claves literales.
    if not valor or valor.startswith(("$", "{", "<")):
        return None
    if valor in {"None", "True", "False", "null", "os.getenv", "os.environ"}:
        return None
    if re.fullmatch(r"[A-Z_][A-Z0-9_]*", valor):
        return None
    return valor


def huella_linea(linea):
    return hashlib.sha256(linea.strip().encode("utf-8")).hexdigest()


def hallazgos_en_texto(ruta, texto):
    """(hallazgos, fixtures exceptuados) de un archivo ya leido."""
    ruta = Path(ruta)
    hallazgos, exceptuados = [], 0
    regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
    for n, linea in enumerate(texto.splitlines(), 1):
        propios = []
        if CLAVE_GOOGLE.search(linea):
            propios.append(f"{ruta}:{n} formato Google {ocultar('')}")
        for m in regla.finditer(linea):
            valor = valor_literal(m)
            if valor is not None:
                propios.append(f"{ruta}:{n} valor {ocultar(valor)}")
        if propios and (ruta.as_posix(), huella_linea(linea)) in FIXTURES_SINTETICOS:
            exceptuados += 1
            continue
        hallazgos.extend(propios)
    return hallazgos, exceptuados


def buscar_en_archivos(con_excepciones=False):
    hallazgos, exceptuados = [], 0
    for ruta in archivos():
        datos = ruta.read_bytes()
        if b"\0" in datos:
            continue
        propios, n = hallazgos_en_texto(ruta, datos.decode("utf-8", errors="ignore"))
        hallazgos.extend(propios)
        exceptuados += n
    return (hallazgos, exceptuados) if con_excepciones else hallazgos


def archivos_limpios():
    hallazgos, exceptuados = buscar_en_archivos(con_excepciones=True)
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:10]}"
    return True, ("ningun valor con forma de secreto; "
                  f"{exceptuados} de {len(FIXTURES_SINTETICOS)} fixtures sinteticos conocidos exceptuados")


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env debe figurar en .gitignore"


def env_no_versionado():
    codigo, listado = git("ls-files", ".env")
    return codigo == 0 and not listado.strip(), "git no debe seguir .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.is_file():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        nombre, sep, valor = linea.partition("=")
        if sep and NOMBRE_SECRETO.fullmatch(nombre.strip()) and valor.strip():
            con_valor.append(nombre.strip())
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def docker_salida(*args):
    r = subprocess.run(["docker", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


def imagen_limpia():
    if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
        return False, "sin imagen indicada: SEC-5 no evaluada"
    imagen = sys.argv[1]
    c1, entorno = docker_salida("image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    c2, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    if c1 or c2:
        return False, "no se pudo inspeccionar la imagen o su historial"
    sospechosos = 0
    for linea in (entorno + "\n" + historial).splitlines():
        sospechosos += sum(valor_literal(m) is not None for m in ASIGNACION.finditer(linea))
        sospechosos += int(bool(CLAVE_GOOGLE.search(linea)))
    if sospechosos:
        return False, f"{imagen} guarda {sospechosos} coincidencias"
    return True, f"{imagen} sin coincidencias en ENV e historial"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def seleccion(argumentos):
    """Sin imagen solo se omite SEC-5, y solo si se pide de forma explicita."""
    if argumentos == [SIN_IMAGEN]:
        return [c for c in COMPROBACIONES if c[0] != "SEC-5"]
    return COMPROBACIONES


def ejecutar(argumentos=None):
    comprobaciones = seleccion(sys.argv[1:] if argumentos is None else argumentos)
    cumplidas = 0
    for id_, descripcion, prueba in comprobaciones:
        try:
            ok, evidencia = prueba()
        except (OSError, RuntimeError, UnicodeError, subprocess.SubprocessError) as error:
            ok, evidencia = False, f"error de comprobacion: {type(error).__name__}"
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += int(ok)
    total = len(comprobaciones)
    if total != len(COMPROBACIONES):
        print("OMITE SEC-5 imagen sin secretos -> no evaluada: modo --sin-imagen")
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
