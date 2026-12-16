"""Mide el guion de la defensa tecnica contra el proyecto.

Uso:
    python medir_guion.py
Se ejecuta desde la raiz del repositorio, con los cambios confirmados en Git:
la cifra de pruebas se obtiene de la suite protegida, que trabaja sobre una
copia del commit actual y con la red externa de Python bloqueada.

Adaptacion de U3.7 a Booking Core AI: los identificadores CA-nn de la ficha
tambien se comprueban; no hay observaciones T-nn porque la transferencia
humana B45/L2 no se realizo, de modo que citar una falla la regla 3.
"""

import importlib.util
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

import ataques
import riesgos
from contar_friccion import normal
from ejemplos_api import EJEMPLOS
from verificar_readme import sin_secretos

GUION = Path("docs/defensa.md")
DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limitaciones.md")
FICHA = Path("docs/ficha_diseno_funcional.md")
SUITE = "verificar_suite_global.py"
PALABRAS_POR_MINUTO = 130
MINUTOS_TOTALES = 8
CLAVES = ("problema", "arquitectura", "riesgos", "demo", "cierre")
MAX_DIAPOSITIVAS = 8
TECNOLOGIAS = (
    "FastAPI", "Docker", "Gemini", "Chroma", "LangGraph", "Redis",
    "PostgreSQL", "Kubernetes", "uvicorn", "pydantic",
)
# .local guarda entornos virtuales e indices: no es codigo del proyecto.
IGNORAR = {
    ".git", ".venv", ".venv-gate2", ".local", "venv", "env", "__pycache__",
    ".pytest_cache", "tests", "vectorstore", "chroma_db",
}
SUFIJOS = {".py", ".txt", ".yaml", ".yml", ""}
IDENTIFICADOR = re.compile(r"\b(R|D|LIM|T|A|CA)-(\d{2})\b")
CIFRA = re.compile(
    r"\b(\d+)\s+(pruebas|riesgos|decisiones|limitaciones|ejemplos)\b"
)
# TODO solo en mayusculas: en un guion en espanol "todo" es una palabra corriente.
PENDIENTE = re.compile(r"(?i:\[COMPLETAR\])|\bTODO\b")


def palabras(texto):
    return len(re.findall(r"\S+", texto))


def hablado(cuerpo):
    """Lo que dices en voz alta: sin tablas, listas ni codigo."""
    lineas = [
        l for l in cuerpo.splitlines()
        if l.strip() and not l.startswith(("|", "- ", "```", "#"))
    ]
    return " ".join(lineas)


def secciones_del_guion(texto):
    """Lista de (clave, minutos, cuerpo) en el orden del archivo."""
    patron = re.compile(
        r"^## \d+\. ([^\n(]+?) \((\d+) min\)\n(.*?)(?=^## |\Z)",
        re.M | re.S,
    )
    return [
        (normal(titulo).split()[0], int(minutos), cuerpo)
        for titulo, minutos, cuerpo in patron.findall(texto)
    ]


def cuerpo_de(texto, clave):
    for c, _, cuerpo in secciones_del_guion(texto):
        if c == clave:
            return cuerpo
    return ""


def observaciones_de_transferencia():
    """Identificadores T-nn del modulo de transferencia, si el proyecto lo tiene."""
    if importlib.util.find_spec("transferencia") is None:
        return set()
    import transferencia

    return {o["id"] for o in transferencia.OBSERVACIONES}


def ids_existentes():
    decisiones = re.findall(
        r"^## (D-\d{2})", DECISIONES.read_text(encoding="utf-8"), re.M
    )
    limitaciones = re.findall(
        r"^\| (LIM-\d{2}) ",
        LIMITACIONES.read_text(encoding="utf-8"), re.M,
    )
    criterios = re.findall(
        r"^- (CA-\d{2}) ", FICHA.read_text(encoding="utf-8"), re.M
    )
    return {
        "R": {r["id"] for r in riesgos.RIESGOS},
        "D": set(decisiones),
        "LIM": set(limitaciones),
        "T": observaciones_de_transferencia(),
        "A": {a["id"] for a in ataques.ATAQUES if a["id"].startswith("A-")},
        "CA": set(criterios),
    }


def citados(cuerpo):
    return {f"{p}-{n}" for p, n in IDENTIFICADOR.findall(cuerpo)}


def secciones_y_tiempo(texto):
    hechas = secciones_del_guion(texto)
    claves = [c for c, _, _ in hechas]
    faltan = [c for c in CLAVES if c not in claves]
    if faltan:
        return False, "faltan las secciones: " + ", ".join(faltan)
    if claves != list(CLAVES):
        return False, "el orden debe ser: " + ", ".join(CLAVES)
    total = sum(m for _, m, _ in hechas)
    if total != MINUTOS_TOTALES:
        return False, (
            f"las secciones suman {total} min y la defensa dura "
            f"{MINUTOS_TOTALES}"
        )
    return True, f"5 secciones, {total} minutos en total"


def palabras_por_seccion(texto):
    problemas, partes = [], []
    for clave, minutos, cuerpo in secciones_del_guion(texto):
        if clave == "demo":
            continue
        n = palabras(hablado(cuerpo))
        tope = minutos * PALABRAS_POR_MINUTO
        partes.append(f"{clave} {n}/{tope}")
        if n > tope:
            problemas.append(
                f"{clave}: {n} palabras y caben {tope} en "
                f"{minutos} min"
            )
    if not partes:
        return False, "no hay secciones habladas que medir"
    if problemas:
        return False, "; ".join(problemas)
    return True, "; ".join(partes)


def identificadores(texto):
    existen = ids_existentes()
    problemas = []
    todos = citados(texto)
    for id_ in sorted(todos):
        if id_ not in existen[id_.split("-")[0]]:
            problemas.append(f"{id_} no existe")
    exigidos = (
        ("arquitectura", "D"), ("riesgos", "R"), ("riesgos", "LIM"),
    )
    for clave, prefijo in exigidos:
        propios = citados(cuerpo_de(texto, clave))
        if not any(i.startswith(prefijo + "-") for i in propios):
            problemas.append(f"{clave} no cita ningun {prefijo}-")
    if problemas:
        return False, "; ".join(problemas)
    return True, (
        f"{len(todos)} identificadores citados, todos existen"
    )


def riesgos_mayores(texto):
    mayor = max(riesgos.residual(r) for r in riesgos.RIESGOS)
    debidos = sorted(
        r["id"] for r in riesgos.RIESGOS
        if riesgos.residual(r) == mayor
    )
    propios = citados(cuerpo_de(texto, "riesgos"))
    faltan = [i for i in debidos if i not in propios]
    if faltan:
        return False, (
            f"con residual {mayor}, el mas alto, no se nombra: "
            + ", ".join(faltan)
        )
    return True, (
        f"se nombran los de residual {mayor}: " + ", ".join(debidos)
    )


def pruebas_que_pasan():
    """Pruebas que pasan en la suite protegida; 0 si no se acredita.

    La suite corre sobre una copia Git del commit actual, sin .env ni indice
    de trabajo y con la red externa de Python bloqueada. Si hay cambios sin
    confirmar o la suite no aprueba, no hay cifra que comparar.
    """
    r = subprocess.run(
        [sys.executable, SUITE], capture_output=True, text=True,
        encoding="utf-8", errors="replace",
    )
    m = re.search(r"(\d+) passed", r.stdout)
    return int(m.group(1)) if m and r.returncode == 0 else 0


def cifras(texto):
    citadas = CIFRA.findall(texto)
    if not citadas:
        return False, "el guion no cita ninguna cifra que comprobar"
    existen = ids_existentes()
    reales = {
        "riesgos": len(existen["R"]),
        "decisiones": len(existen["D"]),
        "limitaciones": len(existen["LIM"]),
        "ejemplos": len(EJEMPLOS),
    }
    if any(sustantivo == "pruebas" for _, sustantivo in citadas):
        reales["pruebas"] = pruebas_que_pasan()
        if not reales["pruebas"]:
            return False, (
                "la suite protegida no acredito ninguna cifra de pruebas: "
                f"confirma los cambios en Git y ejecuta python {SUITE}"
            )
    problemas = [
        f"dice {n} {s} y hay {reales[s]}"
        for n, s in citadas if int(n) != reales[s]
    ]
    if problemas:
        return False, "; ".join(problemas)
    return True, f"{len(citadas)} cifras citadas, todas coinciden"


def archivos_de_codigo():
    """Codigo y configuracion del proyecto, sin entrar en carpetas ignoradas."""
    propio = Path(__file__).name
    for carpeta, subcarpetas, nombres in os.walk("."):
        subcarpetas[:] = sorted(s for s in subcarpetas if s not in IGNORAR)
        for nombre in sorted(nombres):
            ruta = Path(carpeta) / nombre
            if nombre != propio and ruta.suffix in SUFIJOS and ruta.is_file():
                yield ruta


def tecnologias(texto):
    mencionadas = [
        t for t in TECNOLOGIAS
        if re.search(rf"\b{t}\b", texto, re.I)
    ]
    if not mencionadas:
        return False, "el guion no nombra ninguna tecnologia"
    codigo = "\n".join(
        r.read_text(encoding="utf-8", errors="ignore").lower()
        for r in archivos_de_codigo()
    )
    ausentes = [t for t in mencionadas if t.lower() not in codigo]
    if ausentes:
        return False, (
            ", ".join(ausentes) + " no aparece en el codigo ni en la "
            "configuracion"
        )
    return True, "todas existen en el proyecto: " + ", ".join(
        mencionadas
    )


def diapositivas(texto):
    m = re.search(r"^## Diapositivas\n(.*)", texto, re.M | re.S)
    if not m:
        return False, "falta la seccion Diapositivas"
    filas = re.findall(
        r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \|$", m.group(1), re.M
    )
    if not filas:
        return False, "la tabla de diapositivas esta vacia"
    if len(filas) > MAX_DIAPOSITIVAS:
        return False, (
            f"{len(filas)} diapositivas y el maximo es "
            f"{MAX_DIAPOSITIVAS}"
        )
    usadas = {normal(s).split()[0] for _, s, _ in filas}
    sin = [c for c in CLAVES if c not in usadas]
    if sin:
        return False, "ninguna diapositiva para: " + ", ".join(sin)
    return True, f"{len(filas)} diapositivas cubren las 5 secciones"


def demo_coincide(texto):
    import ensayo_demo  # aqui, para no crear un ciclo de importacion

    listados = re.findall(
        r"^- (PASO-\d+) (.+)$", cuerpo_de(texto, "demo"), re.M
    )
    if not listados:
        return False, "la seccion Demo no lista pasos PASO-n"
    reales = [(p["id"], p["titulo"]) for p in ensayo_demo.PASOS]
    if len(listados) != len(reales):
        return False, (
            f"el guion lista {len(listados)} pasos y la demo tiene "
            f"{len(reales)}"
        )
    for (id_g, t_g), (id_d, t_d) in zip(listados, reales):
        if id_g != id_d or normal(t_g.strip()) != normal(t_d):
            return False, f"{id_g} dice '{t_g.strip()}' y la demo '{t_d}'"
    return True, (
        f"los {len(reales)} pasos coinciden con ensayo_demo.py"
    )


def pendientes_y_secretos(texto):
    if PENDIENTE.search(texto):
        return False, "quedan marcas de pendiente en el guion"
    ok, evidencia = sin_secretos(texto)
    return ok, "sin pendientes; " + evidencia if ok else evidencia


REGLAS = (
    ("GUION-1", "secciones y tiempo", secciones_y_tiempo),
    ("GUION-2", "palabras", palabras_por_seccion),
    ("GUION-3", "identificadores", identificadores),
    ("GUION-4", "riesgos mayores", riesgos_mayores),
    ("GUION-5", "cifras", cifras),
    ("GUION-6", "tecnologias", tecnologias),
    ("GUION-7", "diapositivas", diapositivas),
    ("GUION-8", "demo", demo_coincide),
    ("GUION-9", "pendientes y secretos", pendientes_y_secretos),
)


def main():
    if not GUION.exists():
        print(f"no existe {GUION}")
        return 1
    texto = GUION.read_text(encoding="utf-8")
    cumplidas = 0
    for id_, nombre, regla in REGLAS:
        ok, evidencia = regla(texto)
        cumplidas += ok
        marca = "PASA " if ok else "FALLA"
        linea = f"{marca} {id_} {nombre} -> {evidencia}"
        print(textwrap.fill(linea, 70, subsequent_indent="      "))
    total = len(REGLAS)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return 0 if cumplidas == total else 1


if __name__ == "__main__":
    sys.exit(main())
