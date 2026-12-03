"""Core U3.2: comprobar cobertura, ejecutar por TCP y registrar evidencia."""
import argparse
from datetime import datetime
from pathlib import Path
import hashlib
import json
import os
import subprocess
import tempfile

import httpx2

from casos import CASOS, ejecutar_caso
from cliente_externo import base_local, comprobar_api

RAIZ = Path(__file__).resolve().parent
RUTA = RAIZ / "docs" / "registro_pruebas.md"
ESTADOS_OBLIGATORIOS = (404, 405, 422)
COLUMNAS = ("Caso", "Descripción", "Petición", "Esperado", "Obtenido", "Resultado")


def verificar_cobertura(casos):
    errores = []
    validos = [c for c in casos if c["id"].startswith("V-")]
    invalidos = [c for c in casos if c["id"].startswith("I-")]
    if len(validos) < 3:
        errores.append(f"hay {len(validos)} casos validos y se piden 3")
    if len(invalidos) < 5:
        errores.append(f"hay {len(invalidos)} casos invalidos y se piden 5")
    for estado in ESTADOS_OBLIGATORIOS:
        if not any(c["estado"] == estado for c in invalidos):
            errores.append(f"ningun caso invalido espera el estado {estado}")
    if len({c["id"] for c in casos}) != len(casos):
        errores.append("identificadores duplicados")
    if len(validos) + len(invalidos) != len(casos):
        errores.append("identificador sin prefijo V- o I-")
    if any(not 200 <= c["estado"] < 300 for c in validos):
        errores.append("caso valido sin estado 2xx")
    if any(not 400 <= c["estado"] < 500 for c in invalidos):
        errores.append("caso invalido sin estado 4xx")
    for metodo, ruta in (("GET", "/salud"), ("POST", "/consulta")):
        if not any(c["metodo"] == metodo and c["ruta"] == ruta for c in validos):
            errores.append(f"falta caso valido de {metodo} {ruta}")
    if not any(c.get("esperado", {}).get("estado") == "SIN_EVIDENCIA"
               and c.get("esperado", {}).get("fuentes") == [] for c in validos):
        errores.append("falta caso valido de abstencion sin fuentes")
    return errores


def celda(texto):
    return str(texto).replace("|", "/").replace("\r", " ").replace("\n", " ")


def describir(caso):
    # Solo datos ficticios de la tabla, nunca cuerpos recibidos del servidor.
    cuerpo = caso.get("contenido")
    if cuerpo is None and "json" in caso:
        cuerpo = json.dumps(caso["json"], ensure_ascii=False)
    texto = f"{caso['metodo']} {caso['ruta']}"
    if cuerpo is not None:
        texto += " " + (cuerpo if len(cuerpo) <= 40 else cuerpo[:40] + "...")
    if "content_type" in caso:
        texto += " [" + caso["content_type"] + "]"
    return celda(texto)


def registrar(base_url, casos):
    filas = []
    with httpx2.Client(base_url=base_url, timeout=30, trust_env=False,
                       follow_redirects=False) as cliente:
        if not comprobar_api(cliente):
            raise ValueError("Preflight incorrecto")
        for caso in casos:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            filas.append((caso, ok, estado))
    cumplidos = sum(int(ok) for _, ok, _ in filas)
    fecha = datetime.now().astimezone().isoformat(timespec="seconds")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ,
                                       text=True, timeout=10).strip()
    huella = hashlib.sha256((RAIZ / "casos.py").read_bytes()).hexdigest()
    lineas = [
        "# Registro de pruebas de la API",
        "",
        f"Fecha: {fecha}",
        "",
        f"Servicio probado: Booking Core AI 0.2.0 — {base_url} (cliente: httpx2, escenario offline)",
        "",
        f"Revision local de la suite: `{revision}`",
        "",
        f"SHA-256 de casos.py: `{huella}`",
        "",
        f"Resultado: {cumplidos} de {len(filas)} casos cumplidos",
        "",
        "| " + " | ".join(COLUMNAS) + " |",
        "|" + "---|" * len(COLUMNAS),
    ]
    for caso, ok, estado in filas:
        lineas.append(f"| {caso['id']} | {celda(caso['descripcion'])} | "
                      f"{describir(caso)} | {caso['estado']} | {estado} | "
                      f"{'PASA' if ok else 'FALLA'} |")
    lineas.extend(["", "Alcance: pruebas HTTP del contrato académico con datos ficticios. "
                   "No acredita aceptación semántica con Gemini ni seguridad integral."])
    RUTA.parent.mkdir(parents=True, exist_ok=True)
    # No dejar un registro parcial ante fallo de escritura.
    temporal = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=RUTA.parent, delete=False) as archivo:
            temporal = Path(archivo.name)
            archivo.write("\n".join(lineas) + "\n")
        os.replace(temporal, RUTA)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()
    return cumplidos, len(filas)


def main(base_url, casos=None):
    casos = CASOS if casos is None else casos
    errores = verificar_cobertura(casos)
    for error in errores:
        print("ERROR:", error)
    if errores:
        return 1
    try:
        cumplidos, total = registrar(base_url, casos)
    except httpx2.ConnectError:
        print("No se pudo conectar al servicio local. Arranca el servicio offline.")
        return 1
    except (httpx2.RequestError, ValueError, AttributeError, TypeError,
            OSError, subprocess.SubprocessError) as exc:
        print("Registro no generado:", type(exc).__name__)
        return 1
    print(f"Registro escrito en docs/registro_pruebas.md: {cumplidos} de {total} casos")
    return 0 if cumplidos == total else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Registro HTTP Core U3.2; servicio local offline")
    parser.add_argument("base", nargs="?", default="http://127.0.0.1:8000", type=base_local)
    args = parser.parse_args()
    raise SystemExit(main(args.base))
