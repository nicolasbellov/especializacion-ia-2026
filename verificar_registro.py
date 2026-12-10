"""B41/L3: seis comprobaciones documentales, sin Docker ni acceso a red."""
import re
import subprocess
import sys
from pathlib import Path

from buscar_secretos import ASIGNACION, CLAVE_GOOGLE
from escenarios import ESCENARIOS_ENTREGA

RAIZ = Path(__file__).resolve().parent
REGISTRO = RAIZ / "docs/registro_ejecucion.md"
INICIO, FIN = "<!-- AUTO:INICIO -->", "<!-- AUTO:FIN -->"
SECCIONES = ("Qué se observó", "Qué no se probó", "Siguiente paso")
COMMIT = re.compile(r"^\| Commit del código \| ([0-9a-f]{40}) \(([^)]*)\) \|$", re.M)
ESTADO = re.compile(r"sin cambios versionados; 0 cambios versionados; \d+ archivos no seguidos; registro excluido")
CIFRA = re.compile(r"^- Escenarios: (\d+) de (\d+) cumplidos \(por la interfaz\)\.$", re.M)
PRUEBAS = re.compile(r"^- Pruebas automáticas: (\d+) pasan, (\d+) fallan; (\d+) subtests pasan, (\d+) errores, (\d+) omitidos\.$", re.M)
FILA = re.compile(r"^\| ([EC]-\d+) \| ([^|]+?) \| (\d+) \| ([^|]+?) \|$", re.M)
RESPALDO = re.compile(r"^\| ([^|]+?) \| respaldo \| [^|]+ \|$", re.M)


def zonas(texto):
    if texto.count(INICIO) != 1 or texto.count(FIN) != 1:
        raise ValueError("marcas ausentes o duplicadas")
    antes, _, resto = texto.partition(INICIO)
    zona, sep, manual = resto.partition(FIN)
    if not sep or FIN in antes:
        raise ValueError("marcas fuera de orden")
    return zona, manual


def seccion(texto, titulo):
    patron = rf"^## {re.escape(titulo)}[ \t]*\n(.*?)(?=^## |\Z)"
    hallazgos = re.findall(patron, texto, re.M | re.S)
    return hallazgos[0].strip() if len(hallazgos) == 1 else None


def git(raiz, *args):
    r = subprocess.run(["git", *args], cwd=raiz, capture_output=True,
                       encoding="utf-8", errors="replace", timeout=30)
    return r.returncode, r.stdout


def estructura(texto, raiz):
    zona, manual = zonas(texto)
    if not zona.strip() or any(seccion(manual, t) is None for t in SECCIONES):
        return False, "zona automática o secciones manuales ausentes/duplicadas"
    return True, "zona automática y tres secciones manuales"


def manual_completo(texto, raiz):
    _, manual = zonas(texto)
    problemas = [t for t in SECCIONES
                 if len(seccion(manual, t) or "") < 40 or "[COMPLETAR]" in (seccion(manual, t) or "")]
    return not problemas, "secciones incompletas: " + ", ".join(problemas) if problemas else "las tres secciones están escritas"


def commit_vigente(texto, raiz):
    zona, _ = zonas(texto)
    hallazgos = COMMIT.findall(zona)
    if len(hallazgos) != 1:
        return False, "commit ausente o ambiguo"
    revision, estado = hallazgos[0]
    if not ESTADO.fullmatch(estado):
        return False, "ejecución con cambios sin confirmar o estado no acreditado"
    if git(raiz, "cat-file", "-e", revision + "^{commit}")[0]:
        return False, "commit no existe"
    if git(raiz, "merge-base", "--is-ancestor", revision, "HEAD")[0]:
        return False, "commit no es ancestro de HEAD"
    # Los commits documentales son legítimos; cualquier otra diferencia invalida.
    for args in (("diff", "--name-only", "-z", revision, "HEAD", "--"),
                 ("diff", "--name-only", "-z", "HEAD", "--")):
        codigo, salida = git(raiz, *args)
        if codigo:
            return False, "no se pudo comparar el estado Git"
        if any(p and not p.startswith("docs/") for p in salida.split("\0")):
            return False, "el código cambió después de la ejecución o tiene cambios locales"
    return True, revision[:12] + " sigue siendo el código actual (cambios docs permitidos)"


def cifras_coherentes(texto, raiz):
    zona, _ = zonas(texto)
    cifras, pruebas = CIFRA.findall(zona), PRUEBAS.findall(zona)
    if len(cifras) != 1 or len(pruebas) != 1:
        return False, "cifras ausentes o duplicadas"
    cumplidos, total = map(int, cifras[0])
    pasan, fallan, subtests, errores, omitidos = map(int, pruebas[0])
    filas = FILA.findall(zona)
    esperadas = [(e["id"], e["categoria"], e["estado"]) for e in ESCENARIOS_ENTREGA]
    reales = [(i, c.strip(), int(http)) for i, c, http, _ in filas]
    suma = sum(r.strip() == "pasa" for _, _, _, r in filas)
    if reales != esperadas or (len(filas), suma) != (total, cumplidos):
        return False, f"tabla o escenarios inconsistentes: {suma} de {len(filas)}; cifra {cumplidos} de {total}"
    if cumplidos != total or pasan <= 0 or fallan or errores or omitidos != 3:
        return False, "ejecución no aprobada o número de omisiones inesperado"
    if "- CA-12 adicional: pasa; fuera del denominador de entrega." not in zona:
        return False, "CA-12 no acreditado"
    return True, f"{cumplidos} de {total}; {pasan} pruebas pasan, {subtests} subtests, {omitidos} omitidas deliberadamente"


def respaldos_declarados(texto, raiz):
    zona, manual = zonas(texto)
    componentes = RESPALDO.findall(zona)
    if not componentes:
        return True, "no se declaró uso de respaldo"
    limites = (seccion(manual, "Qué no se probó") or "").casefold()
    if "respaldo" not in limites or any(c.strip().casefold() not in limites for c in componentes):
        return False, "Qué no se probó no identifica el componente de respaldo"
    inventario = raiz / "docs/respaldos.md"
    if not inventario.is_file() or not inventario.read_text(encoding="utf-8").strip():
        return False, "falta inventario de respaldos"
    return True, "componentes de respaldo declarados; inventario presente"


def sin_secretos(texto, raiz):
    if CLAVE_GOOGLE.search(texto) or ASIGNACION.search(texto):
        return False, "el registro tiene forma de secreto"
    codigo, salida = git(raiz, "ls-files", "--", ".env")
    if codigo or salida.strip():
        return False, ".env versionado o no se pudo comprobar"
    return True, "sin coincidencias de secretos; .env no versionado"


COMPROBACIONES = (estructura, manual_completo, commit_vigente,
                  cifras_coherentes, respaldos_declarados, sin_secretos)


def comprobar(texto, raiz=RAIZ):
    resultados = {}
    for i, prueba in enumerate(COMPROBACIONES, 1):
        id_ = f"REG-{i}"
        try:
            ok, evidencia = prueba(texto, raiz)
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            ok, evidencia = False, type(error).__name__
        resultados[id_] = bool(ok)
        print(f"{'PASA' if ok else 'FALLA'} {id_} -> {evidencia}", flush=True)
    print(f"{sum(resultados.values())} de 6 comprobaciones cumplidas", flush=True)
    return resultados


def ejecutar():
    if not REGISTRO.is_file():
        print("FALLA REG-1 -> falta registro")
        return False
    return all(comprobar(REGISTRO.read_text(encoding="utf-8")).values())


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)
