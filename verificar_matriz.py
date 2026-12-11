"""B42/L3 — seis comprobaciones MAT adaptadas a la ficha y al oráculo existente."""
import argparse
import os
import re
import tempfile
from pathlib import Path
from unittest.mock import patch
from ejecutar_matriz import (CLASIFICACIONES, abrir_cliente, cargar, ejecutar, huella,
                             registro_de, escribir_registro)

TIPOS = {"valido", "invalido", "borde"}
MINIMO = 4
CAMPOS = ("id", "tipo", "escenario", "peticion", "esperado", "cubre")
FICHA = Path("docs/ficha_diseno_funcional.md")
CODIGO = re.compile(r"\b(?:RF|RNF|CA)-\d{2}\b")
IMPRESCINDIBLE = re.compile(r"^Imprescindible: (.*)$", re.M)
HUELLA = re.compile(r"^Huella de la matriz: ([0-9a-f]{12})$", re.M)
MIN_DECISION = 20

def estructura(matriz):
    problemas, vistos, tipos = [], set(), set()
    if not isinstance(matriz, list):
        return False, "MATRIZ no es lista"
    for e in matriz:
        if not isinstance(e, dict) or not all(c in e for c in CAMPOS):
            problemas.append("escenario incompleto")
            continue
        id_ = e["id"]
        if not isinstance(id_, str) or not id_ or id_ in vistos:
            problemas.append("ID invalido o repetido")
        else:
            vistos.add(id_)
        if e["tipo"] not in TIPOS:
            problemas.append(f"{id_}: tipo invalido")
        else:
            tipos.add(e["tipo"])
        if (not isinstance(e["peticion"], dict) or
            e["peticion"].get("metodo") != "POST" or e["peticion"].get("ruta") != "/consulta" or
            not isinstance(e["esperado"], dict) or not isinstance(e["cubre"], list) or
            not isinstance(e["escenario"], str) or not e["escenario"].strip()):
            problemas.append(f"{id_}: estructura de escenario invalida")
        if "resultado" in e:
            problemas.append(f"{id_}: resultado no debe preescribirse")
    if len(matriz) < MINIMO:
        problemas.append(f"hay {len(matriz)}, se piden {MINIMO}")
    if not TIPOS <= tipos:
        problemas.append(f"faltan tipos {sorted(TIPOS-tipos)}")
    return (False, "; ".join(problemas)) if problemas else (True, f"{len(matriz)} escenarios, los tres tipos")

def esperado_verificable(matriz):
    malos = [e["id"] for e in matriz if type(e["esperado"].get("estado")) is not int
             or not (e["esperado"].get("contiene") or "fuentes" in e["esperado"])]
    return (False, f"sin estado o contenido: {malos}") if malos else (True, "estado y contenido en cada esperado")

def trazabilidad(matriz, ficha=FICHA):
    try:
        texto = ficha.read_text(encoding="utf-8")
    except OSError:
        return False, f"no existe {ficha}"
    codigos = set(CODIGO.findall(texto))
    m = IMPRESCINDIBLE.search(texto)
    exigidos = set(CODIGO.findall(m.group(1))) if m else set()
    if not exigidos:
        return False, "ficha sin imprescindibles identificables"
    usados, malos = set(), []
    for e in matriz:
        if not e["cubre"]:
            malos.append(f"{e['id']}: no cubre nada")
        for codigo in e["cubre"]:
            if codigo not in codigos:
                malos.append(f"{e['id']}: {codigo} no esta en la ficha")
            usados.add(codigo)
    if exigidos - usados:
        malos.append(f"imprescindibles sin escenario: {sorted(exigidos-usados)}")
    return (False, "; ".join(malos)) if malos else (True, f"{len(usados)} codigos; {len(exigidos)}/{len(exigidos)} imprescindibles")

def registro_vigente(matriz, ruta, resultados=None):
    try:
        texto = ruta.read_text(encoding="utf-8")
    except OSError:
        return False, f"no existe {ruta}"
    m = HUELLA.search(texto)
    if not m or m.group(1) != huella(matriz):
        return False, "huella ausente o distinta de la matriz actual"
    # Complemento: la huella por sí sola no acredita la tabla ni el resultado.
    if resultados is not None:
        with tempfile.TemporaryDirectory() as tmp:
            esperado = Path(tmp) / "registro.md"
            escribir_registro(resultados, matriz, esperado)
            def sin_fecha(s):
                return [l for l in s.splitlines() if not l.startswith("Fecha: ")]
            if sin_fecha(texto) != sin_fecha(esperado.read_text(encoding="utf-8")):
                return False, "tabla o resultados distintos de la ejecucion actual"
    return True, f"registro de la matriz {m.group(1)}"

def clasificadas(resultados):
    malos, n = [], 0
    for r in resultados:
        if r["estado"] == 0:
            malos.append(f"{r['id']}: entorno sin respuesta")
            continue
        if r["resultado"] == "PASA":
            continue
        n += 1
        h = r.get("hallazgo")
        if not isinstance(h, dict) or h.get("clasificacion") not in CLASIFICACIONES:
            malos.append(f"{r['id']}: falla sin clasificar")
        elif h["clasificacion"] != "limitacion":
            malos.append(f"{r['id']}: {h['clasificacion']} abierta")
        elif not isinstance(h.get("decision"), str) or len(h["decision"].strip()) < MIN_DECISION:
            malos.append(f"{r['id']}: decision demasiado corta")
    return (False, "; ".join(malos)) if malos else (True, f"{n} limitaciones declaradas" if n else "ninguna falla")

def sin_errores_5xx(resultados):
    malos = [r["id"] for r in resultados if r["estado"] >= 500]
    return (False, f"respuestas 5xx en {malos}") if malos else (True, "ningun escenario provoca un 5xx")

def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--matriz", default="matriz_pruebas")
    a = p.parse_args(argumentos)
    matriz = cargar(a.matriz)
    est = estructura(matriz)
    esperado = esperado_verificable(matriz) if est[0] else (False, "estructura invalida")
    traza = trazabilidad(matriz) if est[0] else (False, "estructura invalida")
    if est[0] and esperado[0] and traza[0]:
        with patch.dict(os.environ, {"BOOKING_CORE_MODO": "offline", "PYTHON_DOTENV_DISABLED": "1"}):
            with abrir_cliente() as c:
                resultados = ejecutar(c, matriz)
        checks = [est, esperado, traza,
                  registro_vigente(matriz, registro_de(a.matriz), resultados),
                  clasificadas(resultados), sin_errores_5xx(resultados)]
    else:
        checks = [est, esperado, traza] + [(False, "no evaluado: precondiciones MAT invalidas")] * 3
    nombres = ("estructura", "esperado claro", "trazabilidad", "registro vigente",
               "fallas clasificadas", "sin errores 5xx")
    for i, (nombre, (ok, evidencia)) in enumerate(zip(nombres, checks), 1):
        print(f"{'PASA' if ok else 'FALLA'} MAT-{i} {nombre} -> {evidencia}")
    n = sum(ok for ok, _ in checks)
    print(f"{n} de 6 comprobaciones cumplidas")
    return 0 if n == 6 else 1

if __name__ == "__main__":
    raise SystemExit(main())
