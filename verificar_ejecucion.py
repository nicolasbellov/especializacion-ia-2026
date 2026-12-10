"""B40/L3: cinco reglas EJE sobre el conjunto de entrega completo."""
import re
import sys
import time
from pathlib import Path

import httpx2
import ejecutar_escenarios as ee
from escenarios import ESCENARIOS_ENTREGA

BITACORA = Path(__file__).resolve().parent / "docs/bitacora_ajustes.md"
COLUMNAS = ["Iteración", "Qué falló", "Palanca", "Cambio", "Antes", "Después", "Decisión"]
CIFRA = re.compile(r"(\d+) de (\d+)")
OBLIGATORIAS = {"fuera de alcance", "error esperado", "control"}


def escenarios_completos(escenarios):
    ids = [e["id"] for e in escenarios]
    categorias = {e["categoria"] for e in escenarios}
    problemas = []
    if len(ids) < 10:
        problemas.append("menos de 10 escenarios")
    if len(ids) != len(set(ids)):
        problemas.append("identificadores repetidos")
    if len(categorias) < 4:
        problemas.append("menos de 4 categorías")
    if OBLIGATORIAS - categorias:
        problemas.append(f"faltan categorías {sorted(OBLIGATORIAS - categorias)}")
    return not problemas, "; ".join(problemas) or f"{len(ids)} escenarios en {len(categorias)} categorías"


def filas_de_la_bitacora(ruta):
    filas = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.startswith("|"):
            continue
        c = [v.strip() for v in linea.strip().strip("|").split("|")]
        if c == COLUMNAS or all(set(v) <= set("-: ") for v in c):
            continue
        if len(c) != len(COLUMNAS):
            raise ValueError("fila sin siete columnas")
        filas.append(dict(zip(COLUMNAS, c)))
    return filas


def cifra(texto):
    m = CIFRA.fullmatch(texto)
    if not m:
        raise ValueError("cifra debe ser N de M")
    n, total = map(int, m.groups())
    if not 0 <= n <= total or total == 0:
        raise ValueError("cifra fuera de rango")
    return n, total


def bitacora_completa(filas):
    problemas, mejoras = [], 0
    if len(filas) < 2:
        problemas.append("menos de dos iteraciones")
    ids = [f["Iteración"] for f in filas]
    if len(ids) != len(set(ids)):
        problemas.append("iteraciones duplicadas")
    for f in filas:
        try:
            if not all(f[c] for c in COLUMNAS):
                raise ValueError("columna vacía")
            a, d = cifra(f["Antes"]), cifra(f["Después"])
            if f["Decisión"] not in ("conservar", "descartar"):
                raise ValueError("decisión debe ser conservar o descartar")
            if f["Decisión"] == "conservar" and a[1] == d[1] and d[0] > a[0]:
                mejoras += 1
        except ValueError as error:
            problemas.append(f"iteración {f['Iteración']}: {error}")
    if mejoras == 0:
        problemas.append("ninguna mejora conservada con denominador constante")
    return not problemas, "; ".join(problemas) or f"{len(filas)} filas, {mejoras} mejoras comparables conservadas"


def solucion_responde():
    problemas = []
    for nombre, (base, _) in ee.DESTINOS.items():
        try:
            with httpx2.Client(base_url=base, timeout=5, trust_env=False,
                               follow_redirects=False) as cliente:
                r = cliente.get("/salud")
                if r.status_code != 200:
                    problemas.append(f"{nombre}: HTTP {r.status_code}")
                else:
                    datos = r.json()
                    if not isinstance(datos, dict) or datos.get("estado") != "ok":
                        problemas.append(f"{nombre}: salud inválida")
                    elif nombre == "api" and datos.get("modelo") != "sin clave":
                        problemas.append("api: laboratorio requiere clave ausente")
        except (httpx2.HTTPError, ValueError):
            problemas.append(f"{nombre}: no responde correctamente")
    return not problemas, "; ".join(problemas) or "API e interfaz responden en /salud; API sin clave"


def medir(escenarios):
    inicio = time.perf_counter()
    resultados = ee.correr("interfaz", escenarios)
    duracion = time.perf_counter() - inicio
    if [r["id"] for r in resultados] != [e["id"] for e in escenarios]:
        raise ValueError("corrida incompleta o fuera de orden")
    return resultados, duracion


def escenarios_cumplen(resultados):
    fallan = [r["id"] for r in resultados if r["motivos"]]
    total = len(resultados)
    return bool(total) and not fallan, f"{total-len(fallan)} de {total}; fallan {fallan}"


def repetible_y_coherente(primera, segunda, filas):
    if ee.firma(primera) != ee.firma(segunda):
        return False, "dos corridas dieron resultados distintos"
    if not primera or any(r["estado"] == 0 for r in primera):
        return False, "corrida vacía o sin respuesta HTTP"
    conservadas = [f for f in filas if f["Decisión"] == "conservar"]
    if not conservadas:
        return False, "sin iteración conservada"
    try:
        anotado = cifra(conservadas[-1]["Después"])
    except ValueError as error:
        return False, str(error)
    real = (sum(not r["motivos"] for r in primera), len(primera))
    if real != anotado:
        return False, f"bitácora {anotado[0]} de {anotado[1]}; corrida {real[0]} de {real[1]}"
    return True, f"dos corridas iguales; {real[0]} de {real[1]} como en la bitácora"


def ejecutar(escenarios=None, ruta=None):
    escenarios = ESCENARIOS_ENTREGA if escenarios is None else escenarios
    ruta = BITACORA if ruta is None else ruta
    reglas = []

    def registrar(id_, resultado):
        ok, detalle = resultado
        reglas.append((id_, bool(ok)))
        print(f"{'PASA' if ok else 'FALLA'} {id_} -> {detalle}", flush=True)

    registrar("EJE-1", escenarios_completos(escenarios))
    try:
        filas = filas_de_la_bitacora(ruta)
        registrar("EJE-2", bitacora_completa(filas))
    except (ValueError, OSError) as error:
        filas = []
        registrar("EJE-2", (False, type(error).__name__))
    registrar("EJE-3", solucion_responde())
    if reglas[-1][1]:
        try:
            primera, t1 = medir(escenarios)
            segunda, t2 = medir(escenarios)
            registrar("EJE-4", escenarios_cumplen(primera))
            registrar("EJE-5", repetible_y_coherente(primera, segunda, filas))
            print(f"Duración corrida 1: {t1:.3f} s; corrida 2: {t2:.3f} s")
            for r in primera:
                if r["motivos"]:
                    print(f"  {r['id']} HTTP {r['estado']}: " + "; ".join(r["motivos"]))
        except (ValueError, httpx2.HTTPError) as error:
            for id_ in ("EJE-4", "EJE-5"):
                if id_ not in {k for k, _ in reglas}:
                    registrar(id_, (False, type(error).__name__))
    else:
        print("EJE-4 y EJE-5 no ejecutados: infraestructura no disponible.")
    n = sum(ok for _, ok in reglas)
    print(f"{n} de 5 comprobaciones cumplidas")
    return len(reglas) == 5 and n == 5


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--respaldo"]):
        sys.exit("Uso: python verificar_ejecucion.py [--respaldo]")
    seleccion = ee.escenarios_respaldo(ESCENARIOS_ENTREGA) if sys.argv[1:] else ESCENARIOS_ENTREGA
    sys.exit(0 if ejecutar(escenarios=seleccion) else 1)
