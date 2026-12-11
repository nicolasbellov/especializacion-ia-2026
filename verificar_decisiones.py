"""B45/L3: cruces documentales; DEC-7 no pasa sin transferencia real."""
import argparse
from collections import Counter
from copy import deepcopy
import importlib
from pathlib import Path
import re
import sys
import tempfile
from unittest.mock import patch

import riesgos
from ataques import ATAQUES
from alucinaciones import SONDAS
from ejecutar_matriz import cargar

DECISIONES = Path("docs/decisiones.md")
LIMITACIONES = Path("docs/limitaciones.md")
README = Path("README.md")
CAMPOS = ("Estado", "Contexto", "Decisión", "Alternativas descartadas", "Costo")
MINIMO_DECISIONES = 5
MIN_TEXTO = 30
ID_D = re.compile(r"\bD-\d{2}\b")
ID_L = re.compile(r"\bLIM-\d{2}\b")


def resultado(malos, detalle):
    return (False, "; ".join(malos)) if malos else (True, detalle)


def leer_decisiones(ruta=None):
    texto = (DECISIONES if ruta is None else ruta).read_text(encoding="utf-8")
    partes = re.split(r"^## (D-\d{2}) .*$", texto, flags=re.M)
    res = {}
    for i in range(1, len(partes), 2):
        id_ = partes[i]
        if id_ in res:
            raise ValueError(f"{id_}: identificador duplicado")
        campos, actual = {}, None
        for linea in partes[i+1].splitlines():
            m = re.match(r"- \*\*(.+?):\*\* ?(.*)", linea)
            if m:
                actual = m.group(1)
                if actual in campos:
                    raise ValueError(f"{id_}: campo duplicado {actual}")
                campos[actual] = m.group(2).strip()
            elif actual and linea.startswith("  "):
                campos[actual] += " " + linea.strip()
        res[id_] = campos
    return res


def leer_limitaciones(ruta=None):
    filas = {}
    for linea in (LIMITACIONES if ruta is None else ruta).read_text(encoding="utf-8").splitlines():
        c = [x.strip() for x in linea.strip().strip("|").split("|")]
        if not c or not ID_L.fullmatch(c[0]):
            continue
        if len(c) != 6 or c[0] in filas:
            raise ValueError(f"{c[0]}: fila mal formada o duplicada")
        filas[c[0]] = dict(zip(("que", "origen", "riesgo", "efecto", "decision"), c[1:]))
    return filas


def transferencia():
    # No crear módulo ni observaciones ficticias para aprobar la regla.
    if not Path("transferencia.py").is_file():
        return None
    return importlib.import_module("transferencia")


def origenes(fila):
    return [x.strip() for x in fila["origen"].split(",")]


def declaradas():
    res = {f"ataques:{a['id']}" for a in ATAQUES
           if (a.get("hallazgo") or {}).get("clasificacion") == "limitacion"}
    res |= {f"alucinaciones:{s['id']}" for s in SONDAS if s.get("decision")}
    for nombre in ("matriz_modelo", "matriz_pruebas"):
        res |= {f"{nombre}:{e['id']}" for e in cargar(nombre)
                if (e.get("hallazgo") or {}).get("clasificacion") == "limitacion"}
    t = transferencia()
    if t is not None:
        res |= {f"transferencia:{o['id']}" for o in t.OBSERVACIONES if o["causa"] == "producto"}
    return res


def decisiones_completas(decisiones):
    malos = []
    if len(decisiones) < MINIMO_DECISIONES:
        malos.append(f"hay {len(decisiones)}, se piden {MINIMO_DECISIONES}")
    for id_, c in decisiones.items():
        falta = [n for n in CAMPOS if not c.get(n)]
        if falta:
            malos.append(f"{id_}: faltan {falta}")
        if c.get("Estado") not in ("vigente", "reemplazada"):
            malos.append(f"{id_}: estado invalido")
    return resultado(malos, f"{len(decisiones)} decisiones con cinco campos")


def costos_reales(decisiones):
    malos = [f"{i}: {c} demasiado corto" for i, d in decisiones.items()
             for c in ("Alternativas descartadas", "Costo") if len(d.get(c, "")) < MIN_TEXTO]
    return resultado(malos, "alternativas y costos explicitos")


def readme_cita(decisiones, ruta=None):
    texto = (README if ruta is None else ruta).read_text(encoding="utf-8")
    ids = set(ID_D.findall(texto))
    malos = [f"el README no cita {i}" for i, d in decisiones.items()
             if d.get("Estado") == "vigente" and i not in ids]
    malos += [f"el README cita {i} y no existe" for i in sorted(ids - decisiones.keys())]
    for p in (DECISIONES, LIMITACIONES):
        if f"]({p.as_posix()})" not in texto:
            malos.append(f"el README no enlaza {p}")
    return resultado(malos, f"{len(ids)} decisiones citadas y dos enlaces")


def limitaciones_completas(filas):
    cuenta = Counter(o for f in filas.values() for o in origenes(f))
    esperadas = declaradas()
    malos = [f"{o} se declara y no esta registrada" for o in sorted(esperadas - cuenta.keys())]
    malos += [f"{o} esta registrada y no se declara" for o in sorted(cuenta.keys() - esperadas)]
    malos += [f"{o}: origen duplicado" for o, n in cuenta.items() if n != 1]
    return resultado(malos, f"{len(esperadas)} origenes declarados en {len(filas)} limitaciones")


def limitaciones_utiles(filas, decisiones=None):
    decisiones = leer_decisiones() if decisiones is None else decisiones
    rs = {r["id"]: r for r in riesgos.RIESGOS}
    malos = []
    for i, f in filas.items():
        if not f["que"].strip():
            malos.append(f"{i}: descripcion vacia")
        for c in ("efecto", "decision"):
            if len(f[c]) < MIN_TEXTO:
                malos.append(f"{i}: {c} demasiado corto")
        citas = set(ID_D.findall(f["decision"]))
        if not citas or any(d not in decisiones or decisiones[d].get("Estado") != "vigente" for d in citas):
            malos.append(f"{i}: decision vigente ausente o desconocida")
        r = rs.get(f["riesgo"])
        if r is None:
            malos.append(f"{i}: el riesgo {f['riesgo']} no existe")
            continue
        if r["estado"] not in ("parcial", "aceptada"):
            malos.append(f"{i}: riesgo {r['id']} no reconoce limite")
        for origen in origenes(f):
            tipo, sep, corto = origen.partition(":")
            if not sep or not tipo or not corto or corto not in r["limites"]:
                malos.append(f"{i}: {r['id']} no lista {origen}")
            # MP-08 del Capstone no es el mismo que MP-08 de la replica.
            if r["id"] == "R-09" and origen != "matriz_modelo:MP-08":
                malos.append(f"{i}: R-09 pertenece exclusivamente a replica B42")
    return resultado(malos, "cada limitacion tiene efecto, decision vigente y riesgo residual")


def readme_limitaciones(filas, ruta=None):
    texto = (README if ruta is None else ruta).read_text(encoding="utf-8")
    ids = set(ID_L.findall(texto))
    malos = [f"el README no menciona {i}" for i in sorted(filas.keys() - ids)]
    malos += [f"el README cita {i} y no existe" for i in sorted(ids - filas.keys())]
    return resultado(malos, f"el README menciona {len(filas)} limitaciones")


def transferencia_registrada(filas):
    t = transferencia()
    if t is None:
        return False, "BLOQUEADA: B45/L2 diferida; sin lector independiente ni observaciones"
    # Una futura transferencia debe aportar pasadas y evidencia; no aprobar
    # por una lista vacia de observaciones o un archivo de nombre coincidente.
    pasadas = getattr(t, "PASADAS", [])
    if not pasadas or not getattr(t, "LECTOR", ""):
        return False, "BLOQUEADA: transferencia sin lector o pasada acreditable"
    ultima = pasadas[-1]
    if not (ultima.get("llego_a_respuesta") is True
            and type(ultima.get("minutos")) in (int, float) and 0 <= ultima["minutos"] <= 30
            and type(ultima.get("preguntas_al_autor")) is int and ultima["preguntas_al_autor"] == 0):
        return False, "BLOQUEADA: no hay pasada final que cumpla la meta"
    malos = []
    for o in t.OBSERVACIONES:
        if o["causa"] == "producto":
            f = filas.get(o.get("ref"))
            if f is None or f"transferencia:{o['id']}" not in origenes(f):
                malos.append(f"{o['id']}: limitacion de transferencia ausente")
    return resultado(malos, "referencias de transferencia coherentes; autenticidad requiere revision humana")


def comprobar():
    d, f = leer_decisiones(), leer_limitaciones()
    return [decisiones_completas(d), costos_reales(d), readme_cita(d),
            limitaciones_completas(f), limitaciones_utiles(f, d),
            readme_limitaciones(f), transferencia_registrada(f)]


def contrapruebas():
    d, f = leer_decisiones(), leer_limitaciones()
    casos = []
    x = deepcopy(d)
    x["D-04"].pop("Costo")
    casos.append(("M1 DEC-1", decisiones_completas(x), "Costo"))
    x = deepcopy(d)
    x["D-07"]["Alternativas descartadas"] = "Ninguna"
    casos.append(("M2 DEC-2", costos_reales(x), "D-07"))
    with tempfile.TemporaryDirectory(prefix="b45_dec_") as tmp:
        ruta = Path(tmp) / "README.md"
        texto = README.read_text(encoding="utf-8")
        ruta.write_text(texto.replace("D-05", "decision omitida"), encoding="utf-8")
        casos.append(("M3 DEC-3", readme_cita(d, ruta), "D-05"))
        real = cargar
        def mutante(nombre):
            datos = deepcopy(real(nombre))
            if nombre == "matriz_pruebas":
                datos[0]["hallazgo"] = {"clasificacion": "limitacion", "decision": "Mutante de prueba"}
            return datos
        with patch(__name__ + ".cargar", side_effect=mutante):
            casos.append(("M4 DEC-4", limitaciones_completas(f), "matriz_pruebas:"))
        x = deepcopy(f)
        x["LIM-03"]["riesgo"] = "R-99"
        casos.append(("M5 DEC-5", limitaciones_utiles(x, d), "R-99"))
        ruta.write_text(texto.replace("LIM-05", "limite omitido"), encoding="utf-8")
        casos.append(("M6 DEC-6", readme_limitaciones(f, ruta), "LIM-05"))
    n = 0
    for nombre, (ok, detalle), marca in casos:
        detectado = not ok and marca in detalle
        n += detectado
        print(f"{'PASA' if detectado else 'FALLA'} {nombre} -> {detalle}")
    restaurada = all(ok for ok, _ in comprobar()[:6])
    print(f"Contrapruebas DEC: {n}/{len(casos)}; base tecnica restaurada: {restaurada}")
    return 0 if n == len(casos) and restaurada else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--contrapruebas", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.contrapruebas:
            return contrapruebas()
        nombres = ("decisiones", "costos reales", "README cita", "limitaciones",
                   "limitaciones utiles", "README las lista", "transferencia")
        checks = comprobar()
        for i, (nombre, (ok, detalle)) in enumerate(zip(nombres, checks), 1):
            marca = "PASA" if ok else ("BLOQUEADA" if i == 7 and detalle.startswith("BLOQUEADA") else "FALLA")
            print(f"{marca} DEC-{i} {nombre} -> {detalle}")
        n = sum(ok for ok, _ in checks)
        print(f"{n} de 7 comprobaciones cumplidas")
        return 0 if n == 7 else 1
    except (OSError, ValueError, KeyError) as e:
        print(f"DEC: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
