"""B40/L2: ejecutar la suite pytest global en copia Git aislada del trabajo local."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile
import xml.etree.ElementTree as ET

RAIZ = Path(__file__).resolve().parent
GUARDIA = '''
import ipaddress
import os
import sys

def local(host):
    if host is None or host == "localhost" or host == b"localhost":
        return True
    try:
        if isinstance(host, bytes):
            host = host.decode("ascii")
        return ipaddress.ip_address(host).is_loopback
    except (ValueError, TypeError, UnicodeError):
        return False

def bloquear(evento, args):
    if evento in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"):
        host = args[0]
    elif evento == "socket.getnameinfo":
        host = args[0][0]
    elif evento in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        direccion = args[1]
        host = direccion[0] if isinstance(direccion, tuple) and direccion else direccion
    else:
        return
    if local(host):
        return
    with open(os.environ["B40_RED_BLOQUEADA"], "a", encoding="utf-8") as registro:
        registro.write(evento + "\\n")
    raise RuntimeError("B40: conexion/DNS externa prohibida")

sys.addaudithook(bloquear)
ACTIVA = True
'''


def ejecutar(solo_commit=False):
    if Path.cwd() != RAIZ:
        raise RuntimeError("Ejecutar desde la raiz del repositorio")
    if not solo_commit:
        subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=RAIZ, check=True)
    diff_antes = subprocess.check_output(["git", "diff", "--binary", "HEAD", "--"], cwd=RAIZ)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip()
    with tempfile.TemporaryDirectory(prefix="b40_global_") as tmp:
        base = Path(tmp)
        copia, guardia, hogar, scratch = (base / nombre for nombre in
                                          ("repo", "guardia", "hogar", "tmp"))
        for ruta in (copia, guardia, hogar, scratch):
            ruta.mkdir()
        archivo = base / "fuentes.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", str(archivo), revision],
                       cwd=RAIZ, check=True, timeout=120)
        with zipfile.ZipFile(archivo) as z:
            z.extractall(copia)
        archivo.unlink()
        if (copia / ".env").exists() or (copia / "vectorstore").exists():
            raise RuntimeError("Copia contiene datos locales no permitidos")
        (guardia / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        bloqueo = base / "red_bloqueada.txt"
        # Solo variables operativas del sistema; no heredar secretos, proxies,
        # configuracion de proveedores, plugins o perfiles del usuario.
        permitidas = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC",
                      "PATHEXT", "OS", "NUMBER_OF_PROCESSORS",
                      "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432"}
        env = {k: v for k, v in os.environ.items() if k.upper() in permitidas}
        env.update(
            HOME=str(hogar), USERPROFILE=str(hogar), APPDATA=str(hogar),
            LOCALAPPDATA=str(hogar), XDG_CONFIG_HOME=str(hogar),
            XDG_CACHE_HOME=str(hogar), TEMP=str(scratch), TMP=str(scratch),
            TMPDIR=str(scratch), PYTHONPATH=os.pathsep.join(map(str, (guardia, copia))),
            PYTHONNOUSERSITE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
            PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
            PYTHON_DOTENV_DISABLED="1", GEMINI_API_KEY="clave-ficticia-b40-sin-validez",
            GEMINI_MODEL="gemini-3.5-flash-lite", BOOKING_CORE_MODO="offline",
            ENTORNO="desarrollo", ANONYMIZED_TELEMETRY="False",
            LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false",
            DO_NOT_TRACK="1", B40_RED_BLOQUEADA=str(bloqueo),
        )
        subprocess.run([sys.executable, "-c",
                        "import sitecustomize; assert sitecustomize.ACTIVA; print('Guardia Python activa')"],
                       cwd=copia, env=env, check=True, timeout=30)
        print("=== PYTEST GLOBAL: copia Git " + revision + " ===", flush=True)
        print("Sin .env ni indice de trabajo; clave ficticia; red externa Python bloqueada.",
              flush=True)
        xml = base / "resultado.xml"
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-ra",
                               "-p", "no:cacheprovider", "--junitxml", str(xml),
                               "--basetemp", str(scratch / "pytest")],
                              cwd=copia, env=env, timeout=1200)
        if xml.exists():
            casos = list(ET.parse(xml).iter("testcase"))
            fallos = sum(c.find("failure") is not None for c in casos)
            errores = sum(c.find("error") is not None for c in casos)
            saltos = [(c.get("classname"), c.get("name"), c.find("skipped").get("message", "")) for c in casos if c.find("skipped") is not None]
            omitidos = len(saltos)
            print(f"JUnit: {len(casos)} casos; {fallos} fallos; {errores} errores; "
                  f"{omitidos} omitidos", flush=True)
        else:
            casos, fallos, errores, omitidos, saltos = [], 0, 0, 0, []
            print("JUnit no disponible", flush=True)
        bloqueados = bloqueo.read_text(encoding="utf-8").splitlines() if bloqueo.exists() else []
        print("Intentos externos Python bloqueados:", len(bloqueados), flush=True)
        print("Codigo pytest:", proc.returncode, flush=True)
        permitidos = {"test_real_respuesta", "test_real_sin_contexto", "test_real_seleccion"}
        saltos_validos = (len(saltos) == 3 and {n for _, n, _ in saltos} == permitidos
                          and all(c.endswith("test_respaldo_real") and "B41: validacion real diferida" in m for c, _, m in saltos))
        print("Omisiones reales declaradas:", omitidos if saltos_validos else 0, flush=True)
        ok = bool(casos) and proc.returncode == 0 and saltos_validos and not (
            fallos or errores or bloqueados)
    if subprocess.check_output(["git", "diff", "--binary", "HEAD", "--"], cwd=RAIZ) != diff_antes:
        raise RuntimeError("Cambios versionados durante la prueba")
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip() != revision:
        raise RuntimeError("HEAD cambio durante la prueba")
    print("Copia temporal eliminada; archivos versionados originales intactos.", flush=True)
    print("SUITE GLOBAL OFFLINE:", "APROBADA" if ok else "NO ACREDITADA", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        if sys.argv[1:] not in ([], ["--solo-commit"]):
            raise RuntimeError("Argumento no reconocido")
        sys.exit(ejecutar(solo_commit=sys.argv[1:] == ["--solo-commit"]))
    except (OSError, RuntimeError, subprocess.SubprocessError, ET.ParseError) as error:
        print("SUITE GLOBAL NO ACREDITADA:", error, flush=True)
        sys.exit(2)
