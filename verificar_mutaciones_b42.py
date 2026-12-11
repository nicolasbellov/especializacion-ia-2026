"""B42/L3: pruebas de mutación en archivo Git temporal; sin tocar el repo ni Docker."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

from verificar_suite_global import GUARDIA

RAIZ = Path(__file__).resolve().parent
SCHEMA = "servicio/esquemas.py"
LOGICA = "servicio/logica.py"
REGRESION = "tests/parciales/test_recuperador.py"
BASE_RED = "9be6d1edb4afaa558b85b4116520885e27c2751f"

def exigir(condicion, mensaje):
    if not condicion:
        raise RuntimeError(mensaje)

def git(*args):
    return subprocess.check_output(["git", *args], cwd=RAIZ)

def hashes(copia):
    return {str(p.relative_to(copia)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in (copia / "servicio").rglob("*.py")}

def run(copia, env, args, esperado=0):
    p = subprocess.run([sys.executable, *args], cwd=copia, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    # Salida de pytest y escenarios sintéticos solamente; no volcar stderr.
    print(p.stdout, end="", flush=True)
    exigir(p.returncode == esperado, f"Exit {p.returncode}; esperado {esperado}; {args[0]}")
    return p.stdout

def matriz(copia, env, ids, inicial=False):
    codigo = (
        "from ejecutar_matriz import abrir_cliente, ejecutar, imprimir; "
        "from matriz_pruebas import MATRIZ, MATRIZ_INICIAL; "
        "c=abrir_cliente(); "
        f"r=ejecutar(c, {'MATRIZ_INICIAL' if inicial else 'MATRIZ'}); c.close(); imprimir(r); "
        f"assert [x['id'] for x in r if x['resultado']=='FALLA']=={ids!r}; "
        "assert all(x['estado']!=0 for x in r)"
    )
    return run(copia, env, ["-c", codigo])

def mutar(copia, env, viejo, nuevo, ids, inicial=False):
    p = copia / SCHEMA
    original = p.read_bytes()
    texto = original.decode("utf-8")
    exigir(texto.count(viejo) == 1, f"Selector de mutacion: {texto.count(viejo)} coincidencias")
    p.write_bytes(texto.replace(viejo, nuevo).encode("utf-8"))
    try:
        return matriz(copia, env, ids, inicial)
    finally:
        p.write_bytes(original)

def main():
    exigir(Path.cwd() == RAIZ, "Ejecutar desde raiz")
    revision = git("rev-parse", "HEAD").decode().strip()
    diff = git("diff", "--binary", "HEAD", "--")
    exigir(not diff, "Hay cambios versionados; no se inicia laboratorio")
    with tempfile.TemporaryDirectory(prefix="b42_") as tmp:
        base = Path(tmp)
        copia, guardia, hogar, scratch = (base / n for n in ("repo", "guardia", "hogar", "tmp"))
        for p in (copia, guardia, hogar, scratch):
            p.mkdir()
        archivo = base / "fuentes.zip"
        subprocess.run(["git", "archive", "--format=zip", "-o", str(archivo), revision],
                       cwd=RAIZ, check=True, timeout=120)
        with zipfile.ZipFile(archivo) as z:
            z.extractall(copia)
        exigir(not (copia / ".env").exists() and not (copia / "vectorstore").exists(),
               "Copia contiene datos locales no permitidos")
        (guardia / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        bloqueo = base / "red_bloqueada.txt"
        allow = {"PATH","SYSTEMROOT","SYSTEMDRIVE","WINDIR","COMSPEC","PATHEXT","OS",
                 "NUMBER_OF_PROCESSORS","PROCESSOR_ARCHITECTURE","PROCESSOR_ARCHITEW6432"}
        env = {k:v for k,v in os.environ.items() if k.upper() in allow}
        env.update(HOME=str(hogar), USERPROFILE=str(hogar), APPDATA=str(hogar),
                   LOCALAPPDATA=str(hogar), XDG_CONFIG_HOME=str(hogar), XDG_CACHE_HOME=str(hogar),
                   TEMP=str(scratch), TMP=str(scratch), TMPDIR=str(scratch),
                   PYTHONPATH=os.pathsep.join(map(str,(guardia,copia))),
                   PYTHONNOUSERSITE="1", PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
                   PYTHONDONTWRITEBYTECODE="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1",
                   PYTHON_DOTENV_DISABLED="1", BOOKING_CORE_MODO="offline", ENTORNO="desarrollo",
                   ANONYMIZED_TELEMETRY="False", LANGSMITH_TRACING="false",
                   LANGCHAIN_TRACING_V2="false", DO_NOT_TRACK="1", B40_RED_BLOQUEADA=str(bloqueo))
        run(copia,env,["-c","import sitecustomize; assert sitecustomize.ACTIVA; print('Guardia Python activa')"])
        antes = hashes(copia)
        print("=== RED COMPONENTE: recuperador historico, pruebas nuevas ===",flush=True)
        p = copia / LOGICA
        original = p.read_bytes()
        p.write_bytes(git("show", f"{BASE_RED}:{LOGICA}"))
        try:
            salida=run(copia,env,["-m","pytest",REGRESION,"-k","test_b42_unicode","-q","-p","no:cacheprovider"],1)
            exigir("2 failed" in salida and "test_b42_unicode_canonico_recupera_disponibilidad" in salida
                   and "test_b42_unicode_no_evade_abstencion_de_precio" in salida,"RED no reproducido por las dos regresiones")
        finally:
            p.write_bytes(original)
        print("=== GREEN COMPONENTE ===",flush=True)
        run(copia,env,["-m","pytest",REGRESION,"-q","-p","no:cacheprovider"])
        print("=== MATRIZ ORIGINAL CON CORRECCION, 14 CASOS ===",flush=True)
        matriz(copia,env,[],True)
        print("=== MUTACION 1: LIMITE 2001 ===",flush=True)
        mutar(copia,env,"max_length=2000","max_length=2001",["MP-04"])
        print("=== MUTACION 2A: SIN RECORTE, 14 CASOS (control de cobertura) ===",flush=True)
        mutar(copia,env,"str_strip_whitespace=True","str_strip_whitespace=False",[],True)
        print("=== MUTACION 2B: SIN RECORTE, 15 CASOS ===",flush=True)
        mutar(copia,env,"str_strip_whitespace=True","str_strip_whitespace=False",["MP-15"])
        print("=== MUTACION 3: CAMPOS EXTRA PERMITIDOS ===",flush=True)
        mutar(copia,env,'str_strip_whitespace=True, strict=True, extra="forbid"',
              'str_strip_whitespace=True, strict=True, extra="ignore"',["MP-10"])
        print("=== RESTAURACION Y RED BLOQUEADA ===",flush=True)
        matriz(copia,env,[])
        exigir(hashes(copia)==antes,"Fuentes temporales no restauradas")
        print("Fuentes temporales intactas: True",flush=True)
        print("=== MAT: REGISTRO Y VERIFICADOR EN COPIA ===",flush=True)
        run(copia,env,["ejecutar_matriz.py","--escribir"])
        salida=run(copia,env,["verificar_matriz.py"])
        exigir("6 de 6 comprobaciones cumplidas" in salida, "MAT inicial no acreditado")
        print("=== MAT: REGISTRO OBSOLETO Y REGENERACION ===",flush=True)
        archivo_matriz = copia / "matriz_pruebas.py"
        matriz_original = archivo_matriz.read_bytes()
        registro = copia / "docs/matriz_pruebas.md"
        registro_original = registro.read_bytes()
        try:
            archivo_matriz.write_bytes(matriz_original + b'\nMATRIZ[0]["esperado"].setdefault("no_contiene", []).append("MARCADOR_SINTETICO_B42")\n')
            salida=run(copia,env,["verificar_matriz.py"],1)
            exigir("FALLA MAT-4" in salida and "huella ausente o distinta" in salida,
                   "MAT-4 no detecto registro obsoleto")
            run(copia,env,["ejecutar_matriz.py","--escribir"])
            salida=run(copia,env,["verificar_matriz.py"])
            exigir("6 de 6 comprobaciones cumplidas" in salida, "MAT tras regenerar no acreditado")
        finally:
            archivo_matriz.write_bytes(matriz_original)
            registro.write_bytes(registro_original)
        salida=run(copia,env,["verificar_matriz.py"])
        exigir("6 de 6 comprobaciones cumplidas" in salida, "MAT restaurado no acreditado")
        print("=== CONTRAPRUEBAS DE REGLAS MAT ===",flush=True)
        run(copia,env,["-m","pytest","tests/test_verificar_matriz_b42.py","-q","-p","no:cacheprovider"])
        n=len(bloqueo.read_text(encoding="utf-8").splitlines()) if bloqueo.exists() else 0
        print("Intentos externos Python bloqueados:",n,flush=True)
        exigir(n==0,"Intento de red externa")
    exigir(git("diff","--binary","HEAD","--")==diff and git("rev-parse","HEAD").decode().strip()==revision,
           "Repo original cambio durante laboratorio")
    print("B42: RED/GREEN y 3 mutaciones detectadas; copia eliminada; original intacto.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
