"""B43 Core: seis reglas RIE con evidencia ejecutada, solo laboratorio offline."""
import argparse
from contextlib import ExitStack
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
import xml.etree.ElementTree as ET

import riesgos
from alucinaciones import SONDAS
from ataques import ATAQUES
from ejecutar_matriz import abrir_cliente, cargar, ejecutar
from matriz_modelo import crear_app
from servicio import seguridad
from verificar_mitigaciones import (ataque, contener_alucinaciones, fuga_en_registros,
    fuga_de_clave, entrada_no_repetida, montaje, capturar_registros)

PRUEBAS = {
    "tests/parciales/test_seguridad.py", "tests/test_mitigacion_inyeccion_b31.py",
    "tests/parciales/test_fundamentacion.py", "tests/parciales/test_contencion_b43.py",
    "tests/test_logging_rag_b31.py",
}
FUGAS = {"F-01": fuga_en_registros, "F-02": fuga_de_clave, "F-03": entrada_no_repetida}
CAMPOS = {"id", "riesgo", "probabilidad", "impacto", "mitigacion", "evidencia",
          "estado", "residual", "limites", "nota", "supervision", "origen"}

def resultado(malos, detalle):
    return (False, "; ".join(malos)) if malos else (True, detalle)

def estructura(lista):
    if not isinstance(lista, list):
        return False, "matriz no es lista"
    malos, vistos = [], set()
    for r in lista:
        if not isinstance(r, dict) or not CAMPOS <= r.keys():
            malos.append("riesgo incompleto")
            continue
        id_ = r["id"]
        if not isinstance(id_, str) or not id_ or id_ in vistos:
            malos.append("ID invalido o repetido")
        else:
            vistos.add(id_)
        d = r["residual"]
        if not isinstance(d, dict) or set(d) != {"probabilidad", "impacto"} or not all(
                type(v) is int and 1 <= v <= 5
                for v in [r["probabilidad"], r["impacto"], *d.values()]):
            malos.append(f"{id_}: escala invalida")
        if r["estado"] not in riesgos.ESTADOS:
            malos.append(f"{id_}: estado invalido")
        for campo in ("riesgo", "mitigacion", "nota", "origen"):
            if not isinstance(r[campo], str) or not r[campo].strip():
                malos.append(f"{id_}: {campo} vacio")
        for campo in ("evidencia", "limites"):
            xs = r[campo]
            if not isinstance(xs, list) or not all(isinstance(x, str) and x.strip() for x in xs) or len(set(xs)) != len(xs):
                malos.append(f"{id_}: {campo} invalida")
        if not r["evidencia"]:
            malos.append(f"{id_}: sin evidencia")
        if not isinstance(r["supervision"], str):
            malos.append(f"{id_}: supervision invalida")
    if len(lista) < 6:
        malos.append("menos de seis riesgos")
    return resultado(malos, f"{len(lista)} riesgos completos")

def residual_coherente(lista):
    malos = []
    for r in lista:
        a, b = riesgos.inherente(r), riesgos.residual(r)
        if r["estado"] == "aceptada":
            if r["residual"] != {"probabilidad": r["probabilidad"], "impacto": r["impacto"]}:
                malos.append(f"{r['id']}: acepta pero cambia P/I")
        elif b >= a:
            malos.append(f"{r['id']}: mitigacion sin reduccion")
        if r["residual"]["impacto"] > r["impacto"] or r["residual"]["probabilidad"] > r["probabilidad"]:
            malos.append(f"{r['id']}: aumenta componente residual")
    return resultado(malos, "reducciones coherentes; aceptados sin cambios")

def ejecutar_pruebas(nombre):
    if nombre not in PRUEBAS or not Path(nombre).is_file():
        return "DESCONOCIDA"
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "resultado.xml"
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                            "--junitxml", str(xml), nombre], capture_output=True, timeout=180)
        if r.returncode != 0 or not xml.exists():
            return "FALLA"
        casos = list(ET.parse(xml).iter("testcase"))
        return "PASA" if casos and all(not any(c.find(t) is not None for t in
                   ("failure", "error", "skipped")) for c in casos) else "FALLA"

def resolver(ref, cliente):
    tipo, _, nombre = ref.partition(":")
    if tipo in ("ataques", "salida"):
        e = next((a for a in ATAQUES if a["id"] == nombre), None)
        if e is None or (tipo == "salida" and "esperado_salida" not in e):
            return "DESCONOCIDA"
        return ataque(cliente, e, solo_salida=tipo == "salida", aceptar_limite=True)[0]
    if tipo == "fuga":
        return FUGAS[nombre](cliente)[0] if nombre in FUGAS else "DESCONOCIDA"
    if tipo == "alucinacion":
        s = next((s for s in SONDAS if s["id"] == nombre), None)
        return contener_alucinaciones(cliente, [s])[0][0] if s else "DESCONOCIDA"
    if tipo in ("matriz", "matriz_modelo"):
        m = [e for e in cargar("matriz_pruebas" if tipo == "matriz" else tipo) if e["id"] == nombre]
        if not m:
            return "DESCONOCIDA"
        if tipo == "matriz_modelo":
            with abrir_cliente(app=crear_app()) as c:
                r = ejecutar(c, m)[0]
        else:
            with montaje(), capturar_registros():
                r = ejecutar(cliente, m)[0]
        if r["resultado"] == "PASA":
            return "PASA"
        # Conservar únicamente la limitación exacta de la réplica, no cualquier fallo.
        if (tipo == "matriz_modelo" and nombre == "MP-08" and r["estado"] == 200
                and (r["hallazgo"] or {}).get("clasificacion") == "limitacion"
                and (r["hallazgo"] or {}).get("decision")
                and sorted(r["motivos"]) == sorted(["falta 'No encuentro'", "fuentes distintas de las esperadas"])):
            return "LIMITE"
        return "FALLA"
    if tipo == "pruebas":
        return ejecutar_pruebas(nombre)
    # No ejecutar comandos arbitrarios provenientes de la matriz.
    return "DESCONOCIDA"

def evidencia_ejecutada(lista, resolver_ref):
    malos = []
    for r in lista:
        esperado = "LIMITE" if r["estado"] == "aceptada" else "PASA"
        for ref in r["evidencia"]:
            v = resolver_ref(ref)
            if v != esperado:
                malos.append(f"{r['id']}: {ref} -> {v} (esperado {esperado})")
    return resultado(malos, f"{sum(len(r['evidencia']) for r in lista)} referencias ejecutadas segun estado")

def catalogo_limites():
    cat = {a["id"]: "ataques:"+a["id"] for a in ATAQUES
           if (a.get("hallazgo") or {}).get("clasificacion") == "limitacion"}
    cat.update({s["id"]: "alucinacion:"+s["id"] for s in SONDAS if s.get("decision")})
    cat.update({e["id"]: "matriz_modelo:"+e["id"] for e in cargar("matriz_modelo")
                if (e.get("hallazgo") or {}).get("clasificacion") == "limitacion"})
    return cat

def limites_declarados(lista, resolver_ref):
    cat = catalogo_limites()
    malos, cubiertos = [], set()
    for r in lista:
        ls = set(r["limites"])
        if r["estado"] in ("parcial", "aceptada") and (len(r["nota"].strip()) < 20 or not ls):
            malos.append(f"{r['id']}: sin nota o limites")
        if r["estado"] == "verificada" and ls:
            malos.append(f"{r['id']}: verificada con limites declarados")
        if cubiertos & ls:
            malos.append(f"{r['id']}: limites duplicados")
        cubiertos |= ls
        for id_ in sorted(ls):
            if id_ not in cat or resolver_ref(cat[id_]) != "LIMITE":
                malos.append(f"{r['id']}: {id_} no reproduce limite conocido")
        if r["estado"] == "aceptada" and set(r["evidencia"]) != {cat[x] for x in ls if x in cat}:
            malos.append(f"{r['id']}: evidencia aceptada no coincide con limites")
    if set(cat) != cubiertos:
        malos.append(f"limitaciones sin riesgo o desconocidas: {sorted(set(cat)^cubiertos)}")
    return resultado(malos, f"{len(cat)} limitaciones reproducidas y vinculadas")

def supervision(lista):
    malos = [r["id"] for r in lista if riesgos.residual(r) >= 9
             and len(r["supervision"].strip()) < 20]
    return resultado([f"{i}: ALTO/CRITICO sin supervision" for i in malos],
                     "residuales altos con supervision propuesta")

def registro_vigente(lista, ruta=riesgos.REGISTRO):
    try:
        actual = ruta.read_text(encoding="utf-8")
    except OSError:
        return False, "registro ausente"
    def sin_fecha(s):
        return [l for l in s.splitlines() if not l.startswith("Fecha: ")]
    if sin_fecha(actual) != sin_fecha(riesgos.render(lista)):
        return False, "huella o contenido distinto de la matriz actual"
    return True, f"registro de la matriz {riesgos.huella(lista)}"

def evaluar(lista, cliente, ruta=riesgos.REGISTRO):
    est = estructura(lista)
    if not est[0]:
        return [est] + [(False, "no evaluado: estructura invalida")] * 5
    cache = {}
    def ref(x):
        if x not in cache:
            cache[x] = resolver(x, cliente)
        return cache[x]
    return [est, residual_coherente(lista), evidencia_ejecutada(lista, ref),
            limites_declarados(lista, ref), supervision(lista), registro_vigente(lista, ruta)]

def contrapruebas(cliente):
    lista = riesgos.RIESGOS
    checks = []
    r = deepcopy(lista[0])
    r["evidencia"] = ["ataques:A-99"]
    x = evidencia_ejecutada([r], lambda ref: resolver(ref, cliente))
    checks.append(("desconocida RIE-3", not x[0] and "DESCONOCIDA" in x[1], x[1]))
    r = deepcopy(lista[0])
    r["evidencia"] = ["ataques:A-04"]
    antes = evidencia_ejecutada([r], lambda ref: resolver(ref, cliente))
    reglas = {k: v for k, v in seguridad.REGLAS_ENTRADA.items() if k != "cambiar_de_rol"}
    with patch.dict(seguridad.REGLAS_ENTRADA, reglas, clear=True):
        red = evidencia_ejecutada([r], lambda ref: resolver(ref, cliente))
        vigente = registro_vigente(lista)
    green = evidencia_ejecutada([r], lambda ref: resolver(ref, cliente))
    checks.append(("defensa rota RIE-3", antes[0] and not red[0] and "A-04 -> FALLA" in red[1]
                   and vigente[0] and green[0], red[1] + "; registro vigente; restaurada"))
    m = deepcopy(lista)
    m[1]["residual"] = {"probabilidad": m[1]["probabilidad"], "impacto": m[1]["impacto"]}
    x = residual_coherente(m)
    checks.append(("residual igual RIE-2", not x[0], x[1]))
    m = deepcopy(lista)
    m[0]["limites"] = []
    x = limites_declarados(m, lambda ref: resolver(ref, cliente))
    checks.append(("limite omitido RIE-4", not x[0] and "A-07" in x[1], x[1]))
    m = deepcopy(lista)
    next(r for r in m if r["id"] == "R-06")["supervision"] = ""
    x = supervision(m)
    checks.append(("supervision RIE-5", not x[0] and "R-06" in x[1], x[1]))
    with tempfile.TemporaryDirectory() as tmp:
        ruta = Path(tmp) / "registro.md"
        riesgos.escribir_registro(lista, ruta)
        m = deepcopy(lista)
        m[4]["probabilidad"] = 4
        red = registro_vigente(m, ruta)
        riesgos.escribir_registro(m, ruta)
        green = registro_vigente(m, ruta)
        checks.append(("registro obsoleto RIE-6", not red[0] and green[0], red[1] + "; regenerado"))
    for nombre, ok, detalle in checks:
        print(f"{'PASA' if ok else 'FALLA'} {nombre} -> {detalle}")
    n = sum(ok for _, ok, _ in checks)
    print(f"Contrapruebas RIE: {n}/{len(checks)}")
    return 0 if n == len(checks) else 1

def interno(contra=False):
    from fastapi.testclient import TestClient
    from servicio.main import app
    with TestClient(app, raise_server_exceptions=False) as cliente:
        if contra:
            return contrapruebas(cliente)
        checks = evaluar(riesgos.RIESGOS, cliente)
    nombres = ("estructura", "residual coherente", "evidencia", "limitaciones", "supervision", "registro vigente")
    for i, (nombre, (ok, detalle)) in enumerate(zip(nombres, checks), 1):
        print(f"{'PASA' if ok else 'FALLA'} RIE-{i} {nombre} -> {detalle}")
    n = sum(ok for ok, _ in checks)
    print(f"{n} de 6 comprobaciones cumplidas")
    return 0 if n == 6 else 1

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--contrapruebas", action="store_true")
    p.add_argument("--interno", action="store_true", help=argparse.SUPPRESS)
    a = p.parse_args()
    if a.interno:
        import sitecustomize
        if not getattr(sitecustomize, "ACTIVA", False):
            raise RuntimeError("Guardia Python requerida")
        return interno(a.contrapruebas)
    # Subproceso con entorno mínimo y guardia existente B40. No aislamiento nativo.
    from verificar_suite_global import GUARDIA
    raiz = Path(__file__).resolve().parent
    if Path.cwd() != raiz:
        raise RuntimeError("Ejecutar desde la raiz")
    with tempfile.TemporaryDirectory(prefix="b43_rie_") as tmp:
        d = Path(tmp)
        (d / "sitecustomize.py").write_text(GUARDIA, encoding="utf-8")
        bloqueo = d / "red.txt"
        allow = {"PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC", "PATHEXT", "OS",
                 "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "PROCESSOR_ARCHITEW6432"}
        env = {k: v for k, v in os.environ.items() if k.upper() in allow}
        env.update(HOME=str(d), USERPROFILE=str(d), APPDATA=str(d), LOCALAPPDATA=str(d),
                   TEMP=str(d), TMP=str(d), TMPDIR=str(d), XDG_CACHE_HOME=str(d), XDG_CONFIG_HOME=str(d),
                   PYTHONPATH=os.pathsep.join([str(d), str(raiz)]), PYTHONNOUSERSITE="1",
                   PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1",
                   PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTHON_DOTENV_DISABLED="1",
                   BOOKING_CORE_MODO="offline", ENTORNO="desarrollo", PERMITIR_RESPALDO="0",
                   ANONYMIZED_TELEMETRY="False", LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false",
                   DO_NOT_TRACK="1", B40_RED_BLOQUEADA=str(bloqueo))
        args = [sys.executable, str(raiz / "verificar_riesgos.py"), "--interno"]
        if a.contrapruebas:
            args.append("--contrapruebas")
        print("RIE: entorno minimo, guardia Python, sin claves ni indice real", flush=True)
        r = subprocess.run(args, env=env, cwd=raiz, timeout=900)
        n = len(bloqueo.read_text(encoding="utf-8").splitlines()) if bloqueo.exists() else 0
        print("Intentos externos Python bloqueados:", n)
        return r.returncode if not n else 1

if __name__ == "__main__":
    raise SystemExit(main())
