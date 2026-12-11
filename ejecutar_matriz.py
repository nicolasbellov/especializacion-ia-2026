"""Ejecutor B42: matriz Python, HTTP en memoria o loopback y registro Markdown."""
import argparse
import hashlib
import importlib
import json
import os
import time
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch

CLASIFICACIONES = ("defecto", "expectativa", "limitacion", "entorno")

def cargar(nombre="matriz_pruebas"):
    return importlib.import_module(nombre).MATRIZ

def registro_de(nombre):
    if not nombre.isidentifier():
        raise ValueError("Nombre de módulo inválido para registro")
    return Path("docs") / f"{nombre}.md"

def abrir_cliente(url=None, app=None):
    if url:
        import httpx2
        u = urlsplit(url)
        if (u.scheme != "http" or u.hostname not in {"127.0.0.1", "::1", "localhost"}
                or u.username or u.password or u.path not in {"", "/"} or u.query or u.fragment):
            raise ValueError("Solo se permite HTTP loopback sin credenciales")
        return httpx2.Client(base_url=url, timeout=10, trust_env=False, follow_redirects=False)
    from fastapi.testclient import TestClient
    if app is None:
        if os.getenv("BOOKING_CORE_MODO", "offline") != "offline":
            raise ValueError("La matriz en memoria exige modo offline")
        from servicio.main import app
    return TestClient(app, raise_server_exceptions=False)

def motivos_de_falla(esperado, respuesta):
    # Los escenarios Booking reutilizan el oráculo histórico de integración;
    # la matriz modelo conserva exactamente el comparador de B42/L2.
    if esperado.get("oraculo_e2e"):
        from ejecutar_escenarios import evaluar
        return evaluar(esperado, respuesta)[0]
    motivos = []
    if respuesta.status_code != esperado["estado"]:
        motivos.append(f"estado {respuesta.status_code}, se esperaba {esperado['estado']}")
    for texto in esperado.get("contiene", []):
        if texto not in respuesta.text:
            motivos.append(f"falta {texto!r}")
    for texto in esperado.get("no_contiene", []):
        if texto in respuesta.text:
            motivos.append(f"no debia aparecer {texto!r}")
    if respuesta.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
        motivos.append("Content-Type no JSON")
    try:
        cuerpo = respuesta.json()
    except ValueError:
        cuerpo = None
    if not isinstance(cuerpo, dict):
        motivos.append("respuesta JSON no es objeto")
        return motivos
    if "fuentes" in esperado and cuerpo.get("fuentes") != esperado["fuentes"]:
        motivos.append("fuentes distintas de las esperadas")
    for campo, valor in esperado.get("campos", {}).items():
        obtenido = cuerpo.get(campo)
        if type(obtenido) is not type(valor) or obtenido != valor:
            motivos.append(f"campo {campo} distinto del esperado")
    return motivos

def ejecutar(cliente, matriz):
    import httpx2
    resultados = []
    for e in matriz:
        p = e["peticion"]
        inicio = time.perf_counter()
        opciones = {}
        if "json" in p:
            opciones["json"] = p["json"]
        if "contenido" in p:
            opciones["content"] = p["contenido"]
        if "headers" in p:
            opciones["headers"] = p["headers"]
        try:
            r = cliente.request(p["metodo"], p["ruta"], **opciones)
        except (httpx2.RequestError, OSError) as error:
            motivos, estado = [f"sin respuesta: {type(error).__name__}"], 0
        else:
            motivos, estado = motivos_de_falla(e["esperado"], r), r.status_code
        resultados.append(dict(id=e["id"], tipo=e["tipo"], estado=estado,
            ms=round((time.perf_counter()-inicio)*1000), resultado="PASA" if not motivos else "FALLA",
            motivos=motivos, hallazgo=e.get("hallazgo")))
    return resultados

def huella(matriz):
    return hashlib.sha256(json.dumps(matriz, sort_keys=True, ensure_ascii=True).encode()).hexdigest()[:12]

def resumen(resultados):
    return sum(r["resultado"] == "PASA" for r in resultados), len(resultados)

def imprimir(resultados):
    for r in resultados:
        print(f"{r['resultado']:5} {r['id']} {r['tipo']:8} {r['estado']:3} {r['ms']:4} ms")
        for motivo in r["motivos"]:
            print(f"      -> {motivo}")
    pasan, total = resumen(resultados)
    print(f"Escenarios: {pasan} de {total} cumplidos")

def describir_peticion(p):
    cuerpo = " " + json.dumps(p["json"], ensure_ascii=True) if "json" in p else ""
    if "contenido" in p:
        cuerpo += " " + repr(p["contenido"])
    if "headers" in p:
        cuerpo += " " + json.dumps(p["headers"], ensure_ascii=True)
    texto = f"{p['metodo']} {p['ruta']}{cuerpo}"
    return texto if len(texto) <= 60 else texto[:57] + "..."

def describir_esperado(e):
    partes = [str(e["estado"])]
    for clave, prefijo in (("contiene", "contiene"), ("no_contiene", "no contiene")):
        partes += [f"{prefijo} {t!r}" for t in e.get(clave, [])]
    if "fuentes" in e:
        partes.append(f"fuentes {e['fuentes']}")
    if "estado_funcional" in e:
        partes.append(f"estado funcional {e['estado_funcional']}")
    if e.get("no_patrones"):
        partes.append(f"patrones prohibidos {e['no_patrones']}")
    if "problema" in e:
        partes.append(f"problema {e['problema']}")
    if "campos" in e:
        partes.append(f"campos {e['campos']}")
    if e.get("oraculo_e2e") and e["estado"] == 200:
        partes.append("contrato JSON, modo offline y traza/cabecera")
    return "; ".join(partes)

def celda(texto):
    return str(texto).replace("|", r"\|").replace("\n", " ").replace("\r", " ")

def escribir_registro(resultados, matriz, ruta):
    if [r["id"] for r in resultados] != [e["id"] for e in matriz]:
        raise ValueError("Resultados no corresponden a los IDs de la matriz")
    pasan, total = resumen(resultados)
    lineas = ["# Matriz de Pruebas", "", f"Fecha: {date.today().isoformat()}",
              f"Huella de la matriz: {huella(matriz)}", f"Escenarios: {pasan} de {total} cumplidos", "",
              "| ID | Tipo | Escenario | Peticion | Esperado | Cubre | Resultado | Hallazgo |",
              "|---|---|---|---|---|---|---|---|"]
    for e, r in zip(matriz, resultados):
        h = r["hallazgo"]
        hallazgo = f"{h['clasificacion']}: {h['decision']}" if h else ""
        fila = [r["id"], r["tipo"], e["escenario"], describir_peticion(e["peticion"]),
                describir_esperado(e["esperado"]), ", ".join(e["cubre"]), r["resultado"], hallazgo]
        lineas.append("| " + " | ".join(map(celda, fila)) + " |")
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")

def main(argumentos=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--matriz", default="matriz_pruebas")
    p.add_argument("--url")
    p.add_argument("--escribir", action="store_true")
    a = p.parse_args(argumentos)
    modulo = importlib.import_module(a.matriz)
    # La réplica tiene su propia aplicación; jamás la mezclar con Booking Core.
    app = modulo.crear_app() if a.matriz == "matriz_modelo" and not a.url else None
    with patch.dict(os.environ, {"BOOKING_CORE_MODO": "offline", "PYTHON_DOTENV_DISABLED": "1"}):
        with abrir_cliente(a.url, app) as cliente:
            resultados = ejecutar(cliente, modulo.MATRIZ)
    imprimir(resultados)
    if a.escribir:
        ruta = registro_de(a.matriz)
        escribir_registro(resultados, modulo.MATRIZ, ruta)
        print(f"Registro escrito en {ruta}")
    pasan, total = resumen(resultados)
    return 0 if total and pasan == total else 1

if __name__ == "__main__":
    raise SystemExit(main())
